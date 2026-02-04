from typing import TypedDict, Literal, List, Annotated
from langgraph.graph.message import add_messages


class State(TypedDict):
    messages: Annotated[list, add_messages]
    last_message: str
    news_url: str
    info: str
    publication_description: str
    image_prompt: str
    user_feedback: str
    type_: Literal["video", "image"]
