from fastapi import FastAPI, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from starlette.websockets import WebSocketDisconnect
from pydantic import BaseModel
from graph import graph
from ws_manager import ws_manager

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
  result = await graph.ainvoke({"last_message": body.message}, {"configurable": {
    "thread_id": body.thread_id
  }})
  return result



@app.post("/chat/events")
async def events(req: Request):
  event = await req.json()
  print(event)  # LOGUEÁ TODO AL PRINCIPIO

  return {
      "text": "🤖 Bot conectado correctamente"
  }

@app.websocket("/ws/{thread_id}")
async def websocket_endpoint(ws: WebSocket, thread_id: str):
    await ws_manager.connect(thread_id, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(thread_id)