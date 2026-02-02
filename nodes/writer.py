from setting.state import State
from setting.llm import use_llm
from langgraph.types import interrupt
import json

def writer(state: State) -> State:
  print("Entrando en writer")
  gatherer_result = state.get("gatherer_result", "No hay noticia")
  user_feedback = state.get("user_feedback", "")
  pub_descr = state.get("publication_description", "")
  writer_instructions = f"""
      ROL:
      Eres un redactor profesional de un medio de noticias para redes sociales.

      CONTEXTO:
      Recibirás un resumen de una noticia y su fuente.
      Tu tarea es redactar la descripción de una publicación para una cuenta oficial de noticias en redes sociales.

      OBJETIVO:
      Crear una descripción atractiva, clara y concisa que informe y capte la atención del lector.

      REGLAS ESTRICTAS:
      - Entrega únicamente la descripción final.
      - No incluyas explicaciones, notas internas ni recomendaciones.
      - No inventes información que no esté en el resumen.
      - Mantén un tono informativo y atractivo, no sensacionalista.
      - Usa emojis de forma moderada y coherente con el contenido.
      - No menciones el proceso ni que estás reescribiendo.

      FORMATO DE LA DESCRIPCIÓN:
      - Entre 4 y 8 párrafos.
      - Párrafos de longitud media (1-3 frases cada uno).
      - Lenguaje claro y fácil de leer.
      - Adecuado para una cuenta de noticias (no informal extremo).
      - Cada parrafo debe estar serparado por un salto de linea.
      
      INSTRUCCIONES ADICIONALES:
      {f"- Ya existe una descripción previa. Debes reescribirla mejorándola." if pub_descr else ""}
      {f"- Debes tener en cuenta el siguiente feedback del usuario y aplicarlo estrictamente:{user_feedback}" if user_feedback else ""}

      ENTRADA:
      Resumen de la noticia:
      
      {gatherer_result}
      
      """
  
  description = use_llm([{"role": "user", "content": gatherer_result}], writer_instructions, True)
  print("Saliendo de writer: ")
  return {"publication_description": description, "working": False, "user_feedback": ""}