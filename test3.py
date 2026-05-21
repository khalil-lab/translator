import asyncio
import numpy as np
from fastapi import FastAPI, WebSocket
import uvicorn
from faster_whisper import WhisperModel
import threading

app = FastAPI()

model = WhisperModel("base", compute_type="int8")

clients = set()

# =========================================================
# WEBSOCKET CONNECTIONS
# =========================================================
@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)

    try:
        while True:
            await asyncio.sleep(1)
    except:
        clients.remove(ws)

# =========================================================
# BROADCAST FUNCTION
# =========================================================
async def broadcast(text):
    dead = []

    for c in clients:
        try:
            await c.send_text(text)
        except:
            dead.append(c)

    for d in dead:
        clients.remove(d)

# =========================================================
# YOUR TRANSCRIBER (MODIFIED)
# =========================================================
def transcriber(audio_queue):
    print("🧠 Whisper running")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    while True:
        chunk = audio_queue.get()
        audio = np.array(chunk, dtype=np.float32)

        segments, _ = model.transcribe(audio, language="ar")
        text = "".join(s.text for s in segments).strip()

        print("📝", text)

        # send to websocket clients
        loop.run_until_complete(broadcast(text))

# =========================================================
# AUDIO PART (keep your code unchanged)
# =========================================================
from collections import deque
import sounddevice as sd
import queue

SAMPLE_RATE = 16000
BLOCK = 320

audio_buffer = deque(maxlen=SAMPLE_RATE * 30)
audio_queue = queue.Queue()

def mic():
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as s:
        while True:
            data, _ = s.read(BLOCK)
            audio_buffer.extend(data[:, 0])

def chunker():
    import time
    while True:
        time.sleep(2.5)

        if len(audio_buffer) < SAMPLE_RATE * 6:
            continue

        chunk = list(audio_buffer)[-SAMPLE_RATE * 6:]
        audio_queue.put(chunk)

# =========================================================
# START EVERYTHING
# =========================================================
def start_backend():
    threading.Thread(target=mic, daemon=True).start()
    threading.Thread(target=chunker, daemon=True).start()
    threading.Thread(target=transcriber, args=(audio_queue,), daemon=True).start()

# start server
if __name__ == "__main__":
    start_backend()
    uvicorn.run(app, host="0.0.0.0", port=8000)