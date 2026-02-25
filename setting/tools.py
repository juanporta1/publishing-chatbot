from langchain.tools import tool, InjectedState, InjectedToolCallId
from pydantic import BaseModel, Field
from setting.llm import use_llm
from langgraph.types import Command, interrupt
from langchain.messages import ToolMessage
from setting.state import State, ClientMessage
from setting.images_model import generate_image_func
from typing_extensions import Annotated
import os
from dotenv import load_dotenv
from ws_manager import ws_manager
import httpx
import asyncio

load_dotenv()

IG_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN")
NGROK_URL = os.getenv("NGROK_URL")
USER_ID = 17841480092137006


class URLInput(BaseModel):
    """Input para extracción de información de URL"""

    url: str = Field(description="Una URL de una noticia dada por el usuario")


@tool(args_schema=URLInput)
async def get_url_information(
    url: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    state: Annotated[dict, InjectedState],
):
    """Extraer la información de una noticia en base a una URL

    Args:
    url: URL de la noticia.
    """
    print(
        """
          Entrando a GET_URL_TOOL
          """
    )
    print(
        f"""
          URL desde GET: {url}
          """
    )
    thread_id = state.get("thread_id")
    if not thread_id:
        interrupt("No hay thread_id en URL")

    first_message: ClientMessage = {
        "text": f"Obteniendo informacion de la URL: {url}",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=first_message)
    info = await use_llm(
        input=url,
        instructions="Debes extraer la mayor cantidad de información que puedas de la noticia que el usuario te entregue. Solo debes responder con la información extraída, nada más.",
        web_search=True,
    )
    print(
        f"""
          Info desde GET: {info}
          """
    )
    state: State = {
        "info": info,
        "news_url": url,
        "messages": [
            ToolMessage(
                f"No le muestres esto al usuario: {info}", tool_call_id=tool_call_id
            )
        ],
    }
    first_message: ClientMessage = {
        "text": f"Esta es la información extraída: \n\n{info}",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=first_message)
    print(
        """
        Saliendo de GET_URL_TOOL
        """
    )
    return Command(update=state, goto="agent")


class WriteInput(BaseModel):
    """Input para extracción de información de URL"""

    info: str = Field(
        description="La información que dio el usuario, completar este campo unicamente si el usuario no dio una URL anteriormente. Sino debe ser un string vacio"
    )
    feedback: str = Field(
        description="Feedback del usuario en caso de que exista, si no existe debe ser un string vacio"
    )


@tool(args_schema=WriteInput)
async def write_publication_description(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    info: str,
    feedback: str,
):
    """
    Escribe la descripción de una publicación para redes sociales
    Args:
    info: Información base con la que se escribirá la descripción.
    feedback: Feedback del usuario. En caso de no existir debe ser un string vacio
    """
    print(
        """
          Entrando a WRITE_TOOL
          """
    )
    print(
        f"""
          Info desde WRITE: {info}
          """
    )
    thread_id = state.get("thread_id")
    if not thread_id:
        interrupt("No hay thread_id desde WRITE")

    message: ClientMessage = {
        "text": f"Estoy escribiendo la descripción de la publicación.",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)

    if info == "":
        info = state.get("info", "")
    print(
        f"""
          Info desde WRITE: {info}
          """
    )

    last_description = state.get("publication_description", "")
    print(
        f"""
          Feedback desde WRITE: {feedback}
          """
    )
    description = await use_llm(
        input=f"""
          TEXTO INFORMATIVO: {info}
          
          {"FEEDBACK: "+ feedback if feedback else ""}
          
          {"DESCRIPCIÓN ANTERIOR: " + last_description if last_description else ""}
        """,
        instructions="""- En base al texto informativo proporcionado, debes escribir UNA descripción para una publicación en redes sociales.
                        - La descripción debe tener un tono informal, cercano y conversacional, como si se lo explicaras a alguien en una charla cotidiana.
                        - Debe ser llamativa, dinámica y fácil de leer para el público general.
                        - Escribe entre 4 y 5 párrafos, y cada párrafo debe ser DESARROLLADO, no frases cortas. Maximo tres frases por parrafo.
                        - Usa abundantes emojis en todos los párrafos (sin exagerar en uno solo), integrándolos de forma natural al texto.
                        - NO incluyas títulos, encabezados ni listas.
                        - NO agregues aclaraciones, fuentes, ni información que no esté explícitamente en el texto informativo.
                        - NO hagas preguntas al lector ni recomendaciones.
                        - Devuelve únicamente la descripción final, sin comentarios adicionales.
                        - Si no tienes acceso a la información o al contenido, indícalo claramente.
                        - Puede que recibas feedback del usuario y tu anterior descripción, en este caso debes reescribir tu anterior descripción siguiendo las intrucciones o recomendaciones del usuario.
                        """,
        web_search=True,
    )
    message: ClientMessage = {
        "text": f"Descripción generada: \n\n{description}",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    print(
        f"""
          Description desde WRITE: {description}
          """
    )
    newState: State = {
        "publication_description": description,
        "messages": [
            ToolMessage(
                f"Descripción creada exitosamente, debes pedir feedback.",
                tool_call_id=tool_call_id,
            )
        ],
        "info": info,
    }
    print(
        """
          Saliendo de WRITE_TOOL
          """
    )
    return Command(update=newState, goto="agent")


class ImageFeedBackInput(BaseModel):
    """Input para reescribir el prompt de la imagen con feedback del usuario"""

    feedback: str = Field(
        description="Feedback del usuario, en caso de que no exista tal debe ser un string vacío"
    )


@tool(args_schema=ImageFeedBackInput)
async def generate_image(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    feedback: str,
):
    """
    Generar una imagen para la publicación

    Args:
    feedback: Feedback o recomendaciones del usuario en caso de que existan, sino un string vacio.
    """

    print(
        """
          Entrado a GENERATE_IMAGE
          """
    )
    thread_id = state.get("thread_id")
    if not thread_id:
        interrupt("No hay thread_id desde GENERATE_IMAGE")

    message: ClientMessage = {
        "text": f"Estoy generando el prompt de la imagen",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    info = state.get("info", "")
    description = state.get("publication_description", "")
    last_prompt = state.get("image_prompt", "")
    url = state.get("news_url", "URL")

    prompt = await use_llm(
        input=f"""
      Informción: {info}
      
      Descripción: {description}
      
      {"Feedback del usuario: " + feedback if feedback else ""}
      
      {"Prompt anterior: " + last_prompt if last_prompt else ""}
      """,
        instructions="""
      - Eres una IA generadora de un prompt para otra IA generadora de imagenes
      - Debes utilizar la información de la noticia que se te provea y la descripción de la publicación para redes sociales y generar el prompt para la imagen de esta publicación.
      - Debes usar mucho lenguaje descriptivo y ser muy especifico con todos los detalles.
      - Puede ser que recibas feedback del usuario, asi como tu anterior prompt generado:
        - En este caso debes reescribir el prompt siguiendo las indicaciones o recomendaciones del usuario.
      """,
    )

    print(
        """
          Generando Imagen
          """
    )
    message: ClientMessage = {
        "text": f"Estoy generando la imagen",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    await generate_image_func(prompt, url.split("/")[-1])

    message: ClientMessage = {
        "data": {"url": f"https://{NGROK_URL}/images/URL.png"},
        "type": "photo",
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    message: ClientMessage = {
        "text": f"Prompt: \n\n{prompt}",
        "type": "text",
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    print(
        """
          Saliendo de GENERATE_IMAGE
          """
    )

    newState: State = {
        "image_prompt": prompt,
        "messages": [
            ToolMessage(
                f"Imagen generada correctamente, debes pedir feedback.",
                tool_call_id=tool_call_id,
            )
        ],
    }
    return Command(update=newState, goto="agent")


@tool
async def generate_video():
    """
    Generar video para la publicación
    """


async def wait_until_ready(creation_id):
    status_url = f"https://graph.facebook.com/v24.0/{creation_id}"
    params = {"fields": "status_code", "access_token": IG_TOKEN}

    async with httpx.AsyncClient() as client:
        while True:
            r = await client.get(status_url, params=params)
            status = r.json().get("status_code")
            print("Estado:", status)

            if status == "FINISHED":
                return
            if status == "ERROR":
                raise Exception("Error procesando el media")

            await asyncio.sleep(2)


@tool
async def publish_image(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
):
    """
    Publica una imagen en instagram
    """

    print(
        """
          Entrando en PUBLISH_IMAGE
          """
    )
    thread_id = state.get("thread_id")
    if not thread_id:
        interrupt("No hay thread_id desde PUBLISH")

    message: ClientMessage = {
        "text": f"Publicando...",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    url = state.get("news_url", "URL")
    image_url = f"https://{NGROK_URL}/images/{url.split('/')[-1]}.png"
    print(image_url)
    caption = state.get("publication_description")
    r = {"id": ""}
    # 1️⃣ Crear media
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"https://graph.facebook.com/v24.0/{USER_ID}/media",
            data={
                "image_url": image_url,
                "caption": caption,
                "access_token": IG_TOKEN,
            },
        )

    print(r.json())
    creation_id = r.json()["id"]
    print("Creation ID:", creation_id)

    # 2️⃣ Esperar procesamiento
    await wait_until_ready(creation_id)

    # 3️⃣ Publicar
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"https://graph.facebook.com/v24.0/{USER_ID}/media_publish",
            data={"creation_id": creation_id, "access_token": IG_TOKEN},
        )

    message: ClientMessage = {
        "text": f"Publicación exitosa, avísame si necesitas hacer otra.",
        "type": "text",
        "can_send": False,
    }
    await ws_manager.send(thread_id=thread_id, message=message)
    print("Publicado:", r.json())
    newState: State = {
        "messages": [
            ToolMessage("Publicación subida exitosamente", tool_call_id=tool_call_id)
        ]
    }

    print(
        """
          Saliendo de PUBLISH_IMAGE
          """
    )
    return Command(update=newState, goto="agent")


# @tool
# async def publish_video(
#     state: Annotated[dict, InjectedState],
#     tool_call_id: Annotated[str, InjectedToolCallId],
# ):
#     print("🎬 Entrando en PUBLISH_VIDEO")

#     thread_id = state.get("thread_id")
#     if not thread_id:
#         interrupt("No hay thread_id")

#     await ws_manager.send(
#         thread_id,
#         {
#             "text": "Subiendo video a Instagram...",
#             "type": "text",
#             "can_send": False,
#         },
#     )

#     url = state.get("video_url")  # URL original
#     filename = url.split("/")[-1]
#     video_url = f"https://{NGROK_URL}/videos/{filename}"

#     caption = state.get("publication_description")

#     async with httpx.AsyncClient(timeout=180) as client:
#         r = await client.post(
#             f"https://graph.facebook.com/v24.0/{USER_ID}/media",
#             data={
#                 "media_type": "VIDEO",
#                 "video_url": video_url,
#                 "caption": caption,
#                 "access_token": IG_TOKEN,
#             },
#         )

#     print(r.json())
#     creation_id = r.json()["id"]

#     # ⏳ OBLIGATORIO
#     await wait_until_ready(creation_id)

#     async with httpx.AsyncClient() as client:
#         r = await client.post(
#             f"https://graph.facebook.com/v24.0/{USER_ID}/media_publish",
#             data={
#                 "creation_id": creation_id,
#                 "access_token": IG_TOKEN,
#             },
#         )

#     print("Publicado video:", r.json())

#     await ws_manager.send(
#         thread_id,
#         {
#             "text": "🎉 Video publicado correctamente",
#             "type": "text",
#             "can_send": False,
#         },
#     )

#     return Command(
#         update={
#             "messages": [
#                 ToolMessage(
#                     "Video publicado exitosamente",
#                     tool_call_id=tool_call_id,
#                 )
#             ]
#         },
#         tool_call_id=tool_call_id,
#     )


tools = [
    write_publication_description,
    get_url_information,
    generate_image,
    generate_video,
    publish_image,
]
