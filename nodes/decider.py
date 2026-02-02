from setting.state import State, Message
from setting.llm import use_llm
from langgraph.types import interrupt
from typing import List
import json

def decider(state: State) -> State:
  phase = state.get("phase", "waiting_url")
  last_message = state.get("last_message")
  messages = state.get("messages", [])
  messages.append({"role": "user", "content": last_message})
  return_dict: State = {}
  
  
  #Determinamos si el usuario a pasado una url, en caso de ser asi la extraemos
  if phase == "waiting_url":
    waiting_for_work_instructions= """
    ROL:
    Eres un clasificador de intención.

    TAREA:
    Determinar si el mensaje contiene una URL de una noticia.

    OUTPUT:
    Responde únicamente con JSON válido con el siguiente esquema:
    {
      "gave_url": boolean,
      "url": string
    }
    
    RESPONDE ÚNICAMENTE CON JSON VÁLIDO.
    NO incluyas texto adicional.
    NO incluyas explicaciones.
    NO incluyas markdown.
    """
    user_intention = use_llm([{"role": "user", "content": last_message}], waiting_for_work_instructions, True)
    # print(user_intention)
    try:
      response = json.loads(user_intention)
      if response["gave_url"]:
        return_dict =  {"phase": "gathering", "working": True, "news_url": response["url"]}
      else:
        return_dict =  {"phase": "waiting_url", "working": False}

    except json.JSONDecodeError:
      interrupt("Decider dio un JSON no valido en waiting_for_url")
  if phase == "writing": 
    pub_description = state.get("publication_description", "")
    waiting_for_feedback_instructions: List[Message] = f"""
    ROL:
    Eres un clasificador de intención.

    TAREA:
    Determinar si el usuario acepta, rechaza o no deja claro su decisión sobre la siguiente descripción.

    DESCRIPCIÓN A EVALUAR:
     
    {pub_description}
     

    REGLAS ESTRICTAS:
    - No inventes información.
    - No asumas intención si no es explícita.
    - Si el usuario no deja clara su decisión, usa null.
    - Responde únicamente con JSON válido.
    - No incluyas texto adicional.
    - No uses markdown.

    FORMATO DE SALIDA (JSON ESTRICTO):
    {{
      "allowed": true | false | null,
      "feedback": "string"
    }}

    CRITERIOS:
    - allowed = true → el usuario acepta claramente la descripción.
    - allowed = false → el usuario la rechaza claramente.
    - allowed = null → el usuario no deja clara su decisión.
    - feedback → solo el feedback explícito del usuario si allowed = false, de lo contrario string vacío.
        
    """
    user_intention = use_llm([{"role": "user", "content": last_message}], waiting_for_feedback_instructions)
    try:
        response = json.loads(user_intention)
        print("user intention", user_intention)
        allowed = response.get("allowed")
        feedback = response.get("feedback", "")
        print("allowed: ", allowed)
        print("feedback: ", feedback)
        if allowed is True:
            return_dict =  {
                "phase": "waiting_type",
                "working": False
            }

        if allowed is False:
            print("USER_FEEDBACK: ", feedback)
            return_dict =  {
                "phase": "writing",
                "working": True,
                "user_feedback": feedback
            }

        if allowed is None:
            return_dict =  {
                "phase": "writing",
                "working": False
            }
        

    except json.JSONDecodeError:
        interrupt(f"JSON inválido devuelto por decider en writing: {user_intention}")
        
        
  if phase == "waiting_type":
    waiting_for_feedback_instructions: List[Message] = f"""
    ROL:
    Eres un clasificador de intención.

    TAREA:
    Determinar si el usuario quiere un video o una imagen. 

    REGLAS ESTRICTAS:
    - No inventes información.
    - No asumas intención si no es explícita.
    - Si el usuario no deja clara su decisión, devuelve un string vacio "".
    - No incluyas texto adicional.
    - No uses markdown.

    FORMATO DE SALIDA(PALABRA UNICA):
    video / image / (string vacio)        
    """
    user_intention = use_llm([{"role": "user", "content": last_message}], waiting_for_feedback_instructions)
    
    if user_intention == "video":
      return_dict =  {"type_": "video", "phase": "scripting_video", "working": True}
    elif user_intention == "image":
      return_dict =  {"type_": "image", "phase": "scripting_image", "working": True}
    else:
      #Se queda esperando el tipo
      return_dict =  {"phase": "waiting_type", "working": False}
    
  if phase == "creating_image":
    waiting_for_feedback_instructions: List[Message] = f"""
    ROL:
    Eres un clasificador de intención.

    TAREA:
    Determinar si al usuario le gusto o no la imagen y el prompt con el que este fue hecho. En caso de que no extraer el feedback que el usuario dé.

    REGLAS ESTRICTAS:
    - No inventes información.
    - No asumas intención si no es explícita(Un "si" o un "no" es explicito).
    - Si el usuario no deja clara su decisión, devuelve un string vacio "".
    - No incluyas texto adicional.
    - No uses markdown.
    - Debes devolver un JSON obligatoriamente.
    - No añadas informacion extra ademas del JSON.

    FORMATO DE SALIDA(JSON OBLIGATORIO):
    {{
      "accepted": true | false | null,
      "feedback": "feedback del usuario"
    }}        
    
    CRITERIOS:
    - accepted = true → el usuario acepta claramente la descripción.
    - accepted = false → el usuario la rechaza claramente.
    - accepted = null → el usuario no deja clara su decisión.
    - feedback → solo el feedback explícito del usuario si accepted = false, de lo contrario string vacío.
    """
    user_intention = use_llm([{"role": "user", "content": last_message}], waiting_for_feedback_instructions)
    try:
        response = json.loads(user_intention)

        accepted = response.get("accepted")
        feedback = response.get("feedback", "")
        print("Accepted: ", accepted, "  Feedback: ", feedback)
        
        if accepted is True:
          return_dict =  {}
        if accepted is False:
          return_dict =  {"phase": "scripting_image", "working": True, "user_feedback": feedback}
        if accepted is None:
          return_dict =  {}
    except json.JSONDecodeError:
        interrupt(f"JSON inválido devuelto por decider en creating_image: {user_intention}")
  print("RETURNDICT DESDE DECIDER: ",return_dict)
  return {**return_dict, "messages": messages}