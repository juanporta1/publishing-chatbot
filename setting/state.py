from typing import TypedDict, Literal, List

class Message(TypedDict):
  role: Literal["user", "assistant", "developer"]
  content: str

class State(TypedDict):
  messages: List[Message] = [{"role": "developer", "content": "Eres un asistente virtual"}]
  last_message: str
  phase: Literal["waiting_url", "gathering", "writing", "waiting_type", "scripting_video", "scripting_image", "creating_video", "creating_image"]
  working: bool
  news_url: str
  gatherer_result: str
  publication_description: str
  image_prompt: str
  user_feedback: str
  type_: Literal["video", "image"]
  