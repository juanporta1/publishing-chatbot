from langgraph.graph import StateGraph, START, END

from nodes.chat import chat
from nodes.decider import decider
from nodes.gatherer import gatherer 
from nodes.writer import writer
from nodes.image_scripter import image_scripter
from nodes.image_creator import image_creator

from setting.store import checkpointer
from setting.state import State


builder = StateGraph(State)
#Nodes
builder.add_node("chat", chat)
builder.add_node("decider", decider)
builder.add_node("gatherer", gatherer)
builder.add_node("writer", writer)
builder.add_node("image_scripter", image_scripter)
builder.add_node("image_creator", image_creator)

#Edges
builder.add_edge(START, "decider")
builder.add_edge("decider", "chat")

def chat_to_next(state:State) -> str:
  phase = state.get("phase", "waiting_url")
  working = state.get("working", False)
  if phase == "waiting_url" or not working:
    return END
  elif phase == "gathering" and working:
    return "gatherer"
  elif phase == "writing" and working:
    return "writer"
  elif phase == "scripting_image" and working:
    return "image_scripter"
  elif phase == "creating_image" and working:
    return "image_creator"
  else: return END
  

builder.add_conditional_edges(
    "chat",
    chat_to_next,
    {
        "gatherer": "gatherer",
        "writer": "writer",
        "image_scripter": "image_scripter",
        "image_creator": "image_creator",
        END: END,
    }
)

builder.add_edge("gatherer", "chat")
builder.add_edge("writer", "chat")
builder.add_edge("image_scripter", "image_creator")
builder.add_edge("image_creator", "chat")


graph = builder.compile(checkpointer)
