from setting.state import State
from setting.llm import use_llm

def image_scripter(state: State) -> State:
  print("Entrando en image_scripter")
  gatherer_result = state.get("gatherer_result", "")
  publication_description = state.get("publication_description", "")
  user_feedback = state.get("user_feedback", "")
  last_image_prompt = state.get("image_prompt", "")
  
  feedback_block = ""
  
  if user_feedback:
        feedback_block = f"""
    FEEDBACK:
    - Ya has generado un prompt y este no ha sido aceptado por el usuario.
    - Reescríbelo en base al feedback del mismo.

    ÚLTIMO PROMPT:
    {last_image_prompt}

    USER FEEDBACK:
    {user_feedback}
    """
  image_prompt_instructions = f"""
    ROL:
    Eres un generador de prompts para una IA generadora de imagenes.
    
    TAREA: 
    Recibiras la información de una noticia y una descripción para una publicación en redes sociales en base a esta noticia. Deberás crear un prompt con lenguaje descriptivo para generar una imagen relacionada directamente con la noticia.

    REGLAS:
    - Debes generar una descripción lo mas fiel posible a la noticia, con mucho lenguaje descriptivo.
    - Solo puedes responder con el prompt. No debes añadir nada más a tu respuesta.
    - La descripción debe ser larga y muy detallada.
    {feedback_block}

  """
  
  prompt = use_llm([{"role": "user", "content": f"""
                     NOTICIA: {gatherer_result}
    
                     DESCRIPCIÓN DE LA PUBLICACIÓN: {publication_description}
                     """}], image_prompt_instructions)
  print("Saliendo de image_scripter: ")
  return {"image_prompt": prompt, "working": True, "phase": "creating_image"}