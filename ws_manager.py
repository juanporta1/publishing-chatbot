from typing import Dict
from fastapi import WebSocket

class WSManager:
    def __init__(self):
        self.connections: Dict[str, WebSocket] = {}

    async def connect(self, thread_id: str, ws: WebSocket):
        await ws.accept()
        self.connections[thread_id] = ws

    async def send(self, thread_id: str, message: str):
        ws = self.connections.get(thread_id)
        if ws:
            await ws.send_json({
                "role": "assistant",
                "content": message
            })

# 👇 ESTA LÍNEA ES CLAVE
ws_manager = WSManager()