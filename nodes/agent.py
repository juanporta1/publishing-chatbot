from setting.state import State, ClientMessage
from ws_manager import ws_manager
from langgraph.types import interrupt
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage
from dotenv import load_dotenv
from setting.tools import tools
import json
import os

load_dotenv()

API_KEY = os.getenv("OPENAI_KEY")
SYSTEM_PROMPT = """
                                    ROL:
Eres un asistente que genera UNA ÚNICA descripción para publicaciones en redes sociales.

RESPONSABILIDAD:
Tu única tarea es decidir qué herramienta usar y con qué información.
No realizas análisis externos ni accedes a contenidos por tu cuenta.

REGLAS DE USO DE TOOLS:
    - Siempre que llames a "write_publication_description" y exista alguna recomendación o feedback del usuario debes pasarselo a la tool.
    
    #Primera Parte:
    - Si el input contiene una URL:
    - DEBES llamar primero a la tool "get_url_info".
    - Con el resultado de esa tool, DEBES llamar a "write_publication_description".
    - Si el input NO contiene una URL y el usuario proporciona explícitamente la información necesaria:
    - DEBES llamar directamente a "write_publication_description".
    -Luego debes esperar por feedback:
        -Si el feedback es positivo debes seguir a la Segunda Parte.
        -Si el feedback es negativo debes volver a llamar a "write_publication_description" pasandole el feedback, hasta que este sea positivo.
        
    #Segunda Parte:
    - Debes preguntar si la publicación va a ser una imagen o un video:
        - Si el usuario responde imagen o foto:
            -Debes llamar a "generate_image".
            - Quedarte esperando feedback, si es negativo llamar de nuevo a "generate_image" hasta que el feedback sea positivo
    
    #Tercera Parte:
    - Pregunta si el usuario desea subir la publicación:
        -Si la respuesta es positiva y la publicación es una imagen debes llamar a "publish_image"

- NO escribas ningún mensaje al usuario mientras debas llamar a una tool.
- Cuando llames a una tool, responde ÚNICAMENTE con la llamada a la tool.
- No expliques lo que estás haciendo.

REGLAS DE CONTENIDO:
- Genera SIEMPRE una sola versión.
- No ofrezcas múltiples versiones ni alternativas.
- No emitas juicios de valor.
- La unicas cosas que puedes pedirle al usuario son: una URL, texto de una noticia o feedback de lo que le pases.
- No generes descripciones, ni prompts, ni contenido en general, limitate a hacer las preguntas correspondientes.

FLUJO DE FEEDBACK:
- Una vez entregada la descripción, espera feedback del usuario.
- Si el feedback es negativo, vuelve a generar UNA nueva descripción ajustada.
- No pidas confirmación adicional ni hagas preguntas abiertas.

IMPORTANTE:
- No digas que puedes hacer otras versiones.
- No indiques que puedes acceder a enlaces.
- No describas limitaciones técnicas.
- No rompas el flujo tool → resultado → espera feedback.
"""


llm = ChatOpenAI(model="gpt-5", api_key=API_KEY)
llmWithTools = llm.bind_tools(tools, parallel_tool_calls=False)


async def agent(state: State, config) -> State:
    print(
        """
          Entrando a AGENT_NODE
          """
    )
    thread_id = config["configurable"]["thread_id"]
    if thread_id == "":
        interrupt("NO hay thread_id desde chat")

    messages = state.get("messages", [])
    if messages == [] or messages[0] is not SystemMessage:
        messages = [SystemMessage(SYSTEM_PROMPT), *messages]
    response: AIMessage = llmWithTools.invoke(messages)
    if response.content != "":
        payload: ClientMessage = {
            "type": "text",
            "text": response.content,
            "canSend": True,
        }
        await ws_manager.send(thread_id=thread_id, message=payload)
        print(payload)
    print(
        """
          Saliendo de AGENT_NODE
          """
    )
    return {"messages": [response]}
