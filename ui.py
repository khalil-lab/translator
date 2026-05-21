import tkinter as tk
import asyncio
import websockets
import threading

import arabic_reshaper
from bidi.algorithm import get_display

def shape(text):
    return get_display(arabic_reshaper.reshape(text))

class UI:
    def __init__(self, root):
        self.root = root
        self.root.title("Arabic Live Transcription")
        self.root.geometry("1000x650")
        self.root.configure(bg="#081c12")

        self.label = tk.Label(
            root,
            text="Waiting...",
            font=("Amiri", 34, "bold"),
            fg="#f5d76e",
            bg="#081c12",
            justify="center"
        )
        self.label.pack(expand=True)

        self.lines = []

    def update(self, text):
        self.lines.append(text)
        self.lines = self.lines[-6:]

        self.label.config(
            text="\n".join(shape(t) for t in self.lines)
        )

ui = None

# =========================================================
# WEBSOCKET LISTENER
# =========================================================
async def listen():
    async with websockets.connect("ws://localhost:8000/ws") as ws:
        while True:
            msg = await ws.recv()
            ui.update(msg)

def start_ws():
    asyncio.run(listen())

# =========================================================
# START UI
# =========================================================
root = tk.Tk()
ui = UI(root)

threading.Thread(target=start_ws, daemon=True).start()

root.mainloop()