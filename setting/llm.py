import openai
from typing import TypedDict
import os
from dotenv import load_dotenv
from typing import Literal, List
load_dotenv()

class Message(TypedDict):
  role: Literal["user", "assistant", "developer"]
  content: str


OPENAI_KEY = os.getenv("OPENAI_KEY")
client = openai.OpenAI(api_key=OPENAI_KEY)

def use_llm(messages: List[Message], instructions: str = "", web_search: bool = False) -> str:
    
    tools = []
    if web_search: tools.append({"type": "web_search_preview_2025_03_11"})
    
    response = client.responses.create(
      model="gpt-5-nano",
      input=messages,
      instructions=instructions,
      tools=tools
    )
    
    return response.output_text
  
# print(use_llm([{"role": "user", "content": "Hello, world!"}], instructions="Respond in a friendly manner."))