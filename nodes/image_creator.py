from setting.state import State
from setting.images_model import generate_image
from langgraph.types import interrupt

def image_creator(state: State,config ) -> State:
  print("Entrando en image_creator")
  prompt = state.get("image_prompt", "")
  thread_id = config.get("configurable", {}).get("thread_id","")
  if thread_id == "":
    interrupt("thread_id no valido en image_creator")
  
  generate_image(prompt, thread_id)
  print("saliendo de image_creator")
  return {'phase': "creating_image", 'working': False}