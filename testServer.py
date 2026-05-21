import tkinter as tk
import threading

# import shared queue from your backend file
# replace "your_backend_file_name" with your actual filename
from test3 import text_queue

import arabic_reshaper
from bidi.algorithm import get_display

# =========================================================
# Arabic shaping
# =========================================================
def shape(text):
    return get_display(arabic_reshaper.reshape(text))

# =========================================================
# UI
# =========================================================
class ArabicUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Live Arabic Transcription")
        self.root.geometry("1000x650")
        self.root.configure(bg="#081c12")

        self.canvas = tk.Canvas(root, bg="#081c12", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.label = tk.Label(
            root,
            text="...",
            font=("Amiri", 34, "bold"),
            fg="#f5d76e",
            bg="#081c12",
            justify="center"
        )

        self.canvas.create_window(500, 325, window=self.label)

        self.lines = []

        self.update_ui()

    # =====================================================
    # UI LOOP (consumes Whisper output)
    # =====================================================
    def update_ui(self):
        while not text_queue.empty():
            text = text_queue.get()

            self.lines.append(text)
            self.lines = self.lines[-6:]  # keep last 6 lines

            formatted = "\n".join(shape(t) for t in self.lines)
            self.label.config(text=formatted)

        self.root.after(200, self.update_ui)

# =========================================================
# RUN UI ONLY
# =========================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = ArabicUI(root)
    root.mainloop()