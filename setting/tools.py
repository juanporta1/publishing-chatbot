from langchain.tools import tool, InjectedState, InjectedToolCallId
from pydantic import BaseModel, Field
from setting.llm import use_llm
from langgraph.types import Command
from langchain.messages import ToolMessage
from setting.state import State
from setting.images_model import generate_image_func
from typing_extensions import Annotated, TypedDict


class URLInput(BaseModel):
    """Input para extracción de información de URL"""

    url: str = Field(description="Una URL de una noticia dada por el usuario")


@tool(args_schema=URLInput)
async def get_url_information(
    url: str, tool_call_id: Annotated[str, InjectedToolCallId]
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
        "messages": [ToolMessage(info, tool_call_id=tool_call_id)],
    }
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
):
    """
    Escribe la descripción de una publicación para redes sociales
    Args:
    info: Información base con la que se escribirá la descripción.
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
    if info == "":
        info = state.get("info", "")
    print(
        f"""
          Info desde WRITE: {info}
          """
    )
    description = await use_llm(
        input="Texto Informativo: " + info,
        instructions="""- En base al texto informativo proporcionado, debes escribir UNA descripción para una publicación en redes sociales.
                        - La descripción debe tener un tono informal, cercano y conversacional, como si se lo explicaras a alguien en una charla cotidiana.
                        - Debe ser llamativa, dinámica y fácil de leer para el público general.
                        - Escribe entre 4 y 8 párrafos, y cada párrafo debe ser DESARROLLADO, no frases cortas.
                        - Usa abundantes emojis en todos los párrafos (sin exagerar en uno solo), integrándolos de forma natural al texto.
                        - NO incluyas títulos, encabezados ni listas.
                        - NO agregues aclaraciones, fuentes, ni información que no esté explícitamente en el texto informativo.
                        - NO hagas preguntas al lector ni recomendaciones.
                        - Devuelve únicamente la descripción final, sin comentarios adicionales.
                        - Si no tienes acceso a la información o al contenido, indícalo claramente.
                        """,
        web_search=True,
    )
    print(
        f"""
          Description desde WRITE: {description}
          """
    )
    newState: State = {
        "publication_description": description,
        "messages": [
            ToolMessage(
                f"Debes mostrarle esto al usuario: {description}",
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


class FeedBackInput(BaseModel):
    """Input para reescribir descripción de la publicación con feedback del usuario."""

    feedback: str = Field(description="Feedback del usuario")


@tool(args_schema=FeedBackInput)
async def rewrite_description_with_feedback(
    feedback: str,
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
):
    """
    Reescribe la descripcion de una publicación tras recibir feedback del usuario.

    Args:
    feedback: Feedback del usuario.
    """
    print(
        """
          Entrando a REWRITE_TOOL
          """
    )
    print(
        f"""
          Feedback desde REWRITE: {feedback}
          """
    )
    description = state.get("publication_description", "")
    info = state.get("info", "")
    rewrited_description = await use_llm(
        instructions=f"""
        - Debes reescribir una descripción de una publicación en redes sociales que te dara el usuario.
        - Debes utilizar unicamente la información que se te provea.
        - Debes seguir las recomendaciones y cambios deseados por el usuario.
        - Debes unicamente devolver la nueva descripción, no preguntes ni recomiendes nada.
        - En caso de no tener acceso a la pagina o a la información, avisa.
      """,
        input=f"""
      DESCRIPCIÓN ANTERIOR: {description})
      
      INFORMACÓN: {info}

      CAMBIOS DESEADOS POR EL USUARIO(FEEDBACK DE LA DESCRIPCIÓN ANTERIOR): {feedback}
      """,
    )
    print(
        f"""
          Description desde REWRITE: {rewrited_description}
          """
    )
    newState: State = {
        "user_feedback": feedback,
        "publication_description": rewrited_description,
        "messages": [
            ToolMessage(
                f"Debes mostrarle esto al usuario: {rewrited_description}",
                tool_call_id=tool_call_id,
            )
        ],
    }
    print(
        """
          Saliendo de REWRITE_TOOL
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
    state: Annotated[State, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    feedback: str,
):
    """
    Generar una imagen para la publicación
    """

    print(
        """
          Entrado a GENERATE_IMAGE
          """
    )
    info = state.get("info", "")
    description = state.get("publication_description", "")
    last_prompt = state.get("image_prompt", "")
    prompt = use_llm(
        input=f"""
      Informción: {info}
      
      Descripción: {description}
      
      {"Feedback del usuario: " + feedback if feedback else ""}
      
      {"Prompt anterior: " + prompt if prompt else ""}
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
          Saliendo de GENERATE_IMAGE
          """
    )

    newState: State = {"image_prompt": prompt}


@tool
async def generate_video():
    """
    Generar video para la publicación
    """


tools = [
    write_publication_description,
    get_url_information,
    rewrite_description_with_feedback,
    generate_image,
    generate_video,
]
