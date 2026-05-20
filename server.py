from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import asyncio

app = FastAPI()

# connected websockets
_clients: set[WebSocket] = set()
_clients_lock = asyncio.Lock()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    async with _clients_lock:
        _clients.add(websocket)
    try:
        while True:
            # keep connection open; ignore incoming messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        async with _clients_lock:
            _clients.discard(websocket)


async def broadcast(message: str) -> None:
    """Send a text message to all connected WebSocket clients."""
    to_remove = []
    async with _clients_lock:
        for ws in list(_clients):
            try:
                await ws.send_text(message)
            except Exception:
                to_remove.append(ws)

        for ws in to_remove:
            _clients.discard(ws)


@app.get("/")
async def root():
    return {"status": "ok", "service": "translator-server"}
from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import asyncio

app = FastAPI()

clients = []

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    clients.append(websocket)

    try:
        while True:
            await asyncio.sleep(1)

    except Exception:
        clients.remove(websocket)


async def broadcast(message: str):
    disconnected = []

    for client in clients:
        try:
            await client.send_text(message)
        except Exception:
            disconnected.append(client)

    for client in disconnected:
        if client in clients:
            clients.remove(client)