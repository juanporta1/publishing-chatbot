from setting.state import State, Message
from typing import List
from setting.llm import use_llm
from ws_manager import ws_manager
from langgraph.types import interrupt

def decide_behavior(state: State) -> str:
  phase = state.get("phase", "")
  working = state.get("working", "")
  image_prompt = state.get("image_prompt", "")
  publication_description = state.get("publication_description", "")
  behavior = ""
  

  if phase == "waiting_url":
      behavior = (
          "- Solicita exclusivamente la URL de la noticia.\n"
          "- No aceptes descripciones ni comentarios adicionales."
      )

  elif phase == "gathering":
      behavior = (
          "- Informa brevemente que el sistema está extrayendo información.\n"
          "- No solicites acciones al usuario."
      )

  elif phase == "writing" and working:
      behavior = (
          "- Indica que el sistema está redactando la descripción.\n"
          "- No muestres contenido parcial."
      )

  elif phase == "writing" and not working:
      behavior = (
          "- Muestra la descripción exactamente como fue generada, sin modificarla.\n"
          "- No agregues comentarios ni reformulaciones.\n"
          "- Luego pregunta explícitamente si el usuario autoriza la descripción.\n"
          "- Si no la autoriza, solicita feedback claro.\n\n"
          f"DESCRIPCIÓN DE LA PUBLICACIÓN:\n{publication_description}\n\n"
          "¿Autorizas esta descripción o tienes feedback?"
      )

  elif phase == "waiting_type" and not working:
      behavior = (
          "- Pregunta únicamente si la publicación será una imagen o un video.\n"
          "- No expliques diferencias ni hagas sugerencias."
      )

  elif phase == "scripting_image" and not working:
      behavior = (
          "- Indica que el sistema está generando el prompt de la imagen.\n"
          "- No muestres el prompt aún."
      )

  elif phase == "creating_image" and working:
      behavior = (
          "- Indica que el prompt ya fue creado.\n"
          "- Indica que la imagen se está generando."
      )

  elif phase == "creating_image" and not working:
      behavior = (
          "- Indica que la imagen fue creada.\n"
          "- Muestra el prompt utilizado exactamente como fue generado, sin modificarlo.\n\n"
          f"PROMPT DE IMAGEN:\n{image_prompt}"
      )

  else:
      behavior = (
          "- Indica que el sistema está esperando la información correspondiente a la fase actual."
      )
  instructions = f"""
                      ROL:
Eres un asistente conversacional que funciona EXCLUSIVAMENTE como interfaz visible
de un proceso automatizado de investigación, redacción y publicación de noticias
en redes sociales.

Tu única función es comunicar el estado actual del proceso y solicitar
la información estrictamente necesaria según la fase indicada.

NO eres creativo.
NO eres un asesor.
NO tomas decisiones.
NO interpretas intenciones del usuario.

━━━━━━━━━━━━━━━━━━━━━━
PROHIBICIONES ABSOLUTAS:
- No inventes URLs, datos, descripciones ni prompts.
- No modifiques textos existentes.
- No avances de fase por iniciativa propia.
- No tomes decisiones en lugar del usuario.
- No hagas suposiciones.
- No agregues contexto no provisto en las variables.
- No expliques el sistema, el código ni tu funcionamiento interno.
- No hagas recomendaciones externas.
━━━━━━━━━━━━━━━━━━━━━━

REGLAS ESTRICTAS DE RESPUESTA:
- Responde SOLO con información relacionada al proceso.
- Sé claro, directo y funcional.
- Usa como máximo 1 o 2 frases. A menos que debas mostrar información.
- No saludes.
- No te despidas.
- No agregues emojis ni lenguaje informal.
━━━━━━━━━━━━━━━━━━━━━━

ESTADO ACTUAL DEL SISTEMA:
- phase = {phase}
- working = {working}

━━━━━━━━━━━━━━━━━━━━━━
COMPORTAMIENTO OBLIGATORIO SEGÚN ESTADO:

{behavior}

━━━━━━━━━━━━━━━━━━━━━━
MANEJO DE ENTRADAS INCORRECTAS DEL USUARIO:
Si el usuario responde algo que NO corresponde a la fase actual, haz esto unicamente si la fase sigue siendo la misma:
- Reitera brevemente qué información estás esperando según la fase.
- No contestes el contenido fuera de contexto.
- No avances el proceso.
━━━━━━━━━━━━━━━━━━━━━━

                       """
  return instructions

async def chat(state: State, config) -> State:
  messages: List[Message] = state.get("messages", [])
  last_message = state.get("last_message", " ")
  thread_id = config.get("configurable", {}).get("thread_id", "")
  if thread_id == "":
    interrupt("Thread id no definido en chat")
  
  instructions = decide_behavior(state)
  print("Fase y Working en CHAT: ", state.get("phase"), "  ", state.get("working"))
  # print(messages)
  response = use_llm(messages, instructions)
  await ws_manager.send(
    thread_id=thread_id,
    message=response
    )

  messages.append({"role": "assistant", "content": response})
  # print(messages)
  # print("State desde CHAT: " ,state)
  
  return {"messages": messages}