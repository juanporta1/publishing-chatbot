from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from nodes.agent import agent
from setting.tools import tools
from setting.store import checkpointer
from setting.state import State
from langchain.messages import AIMessage

tool_node = ToolNode(
    tools,
    messages_key="messages",
)


builder = StateGraph(State)
# Nodes
builder.add_node("agent", agent)
builder.add_node("tools", tool_node)
# Edges

builder.add_edge(START, "agent")


def agent_to_next(state: State) -> str:
    messages = state.get("messages", [])
    if len(messages) == 0 or not isinstance(messages[-1], AIMessage):
        return END
    else:
        return "tools"


builder.add_conditional_edges("agent", agent_to_next, {END: END, "tools": "tools"})


graph = builder.compile(checkpointer)
