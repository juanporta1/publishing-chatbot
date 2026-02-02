from setting.state import State
from setting.llm import use_llm

def gatherer(state: State) -> State:
  url = state.get("news_url", "")
  print("Entrando en Gatherer")
  response = use_llm(url, "Debes extraer la información de la noticia que recibiras a traves de una url. Obvia información no relacionada a la noticia. Debes entregar unicamente los titulos y los parrafos sin dar información extra ni debes preguntar si el usuario quiere algo más ni decir que es lo que vas a hacer, simplemente entregar la información pertinente. Sabemos que no puedes acceder a la información directamente, simplemente saca la información mas importante. Siempre añade al final la URL de la noticia.", True)
  print("Saliendo de Gatherer: " )
  return {"gatherer_result": response, "phase": "writing"}
  
  