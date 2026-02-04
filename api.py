from fastapi import FastAPI, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from starlette.websockets import WebSocketDisconnect
from pydantic import BaseModel
from graph import graph
from setting.state import State
from ws_manager import ws_manager
from langchain_core.messages import HumanMessage


class ReceiveMessage(BaseModel):
    thread_id: str
    message: str


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # en dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/receive-message")
async def receive(body: ReceiveMessage):
    print(body)
    updated_state = State(
        messages=[HumanMessage(body.message)], last_message=body.message
    )
    result = await graph.ainvoke(
        updated_state, {"configurable": {"thread_id": body.thread_id}}
    )
    return result


@app.post("/chat/events")
async def events(req: Request):
    event = await req.json()
    print(event)  # LOGUEÁ TODO AL PRINCIPIO

    return {"text": "🤖 Bot conectado correctamente"}


@app.websocket("/ws/{thread_id}")
async def websocket_endpoint(ws: WebSocket, thread_id: str):
    await ws_manager.connect(thread_id, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(thread_id)
