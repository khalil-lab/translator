from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import asyncio

app = FastAPI()

clients: set[WebSocket] = set()
lock = asyncio.Lock()

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    async with lock:
        clients.add(websocket)

    try:
        while True:
            # keep alive; optionally receive messages
            await websocket.receive_text()

    except WebSocketDisconnect:
        async with lock:
            clients.discard(websocket)


async def broadcast(message: str):
    dead = []

    async with lock:
        for ws in clients:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        for ws in dead:
            clients.discard(ws)