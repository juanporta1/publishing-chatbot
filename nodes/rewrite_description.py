from setting.state import State
from setting.llm import use_llm
from langgraph.types import Command


def rewrite_description(state: State) -> State:
  description = state.get("publication_description", "")
  info = state.get("info", "")
  feedback = state.get("user_feedback", "")
  rewrited_description = use_llm(instructions= f"""
        - Debes reescribir una descripción de una publicación en redes sociales que te dara el usuario.
        - Debes utilizar unicamente la información que se te provea.
        - Debes seguir las recomendaciones y cambios deseados por el usuario.
        - Debes unicamente devolver la nueva descripción, no preguntes ni recomiendes nada.
        - En caso de no tener acceso a la pagina o a la información, avisa.
      """,
      input= f"""
      DESCRIPCIÓN ANTERIOR: {description})
      
      INFORMACÓN: {info}

      CAMBIOS DESEADOS POR EL USUARIO(FEEDBACK DE LA DESCRIPCIÓN ANTERIOR): {feedback}
      """
  )
  
  return {"publication_description": rewrited_description}