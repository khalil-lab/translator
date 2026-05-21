import tkinter as tk
import random
import time

# Example "local function" that generates text
def generate_text():
    words = ["Hello", "Bonjour", "Hola", "Ciao", "Hallo", "Konnichiwa"]
    return f"{random.choice(words)} - {random.randint(1, 100)}"

class LiveTextApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Live Text Generator")

        self.label = tk.Label(
            root,
            text="Starting...",
            font=("Arial", 24),
            padx=20,
            pady=20
        )
        self.label.pack()

        self.update_text()  # start loop

    def update_text(self):
        new_text = generate_text()
        self.label.config(text=new_text)

        # update again after 1000 ms (1 second)
        self.root.after(1000, self.update_text)


if __name__ == "__main__":
    root = tk.Tk()
    app = LiveTextApp(root)
    root.mainloop()