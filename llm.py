import requests
from pathlib import Path

KHUTBA_CONTEXT = Path("context/khutba.txt").read_text(encoding="utf-8")

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"



def translate(arabic_text):
    prompt = f"""
You are a real-time Arabic to French interpreter.

Rules:
- Keep the translation natural and concise.
- Maintain Islamic terminology accurately.
- Use the khutba context to stabilize meaning.
- Avoid hallucinations.
- Produce clean French subtitles.

Khutba Context:
{KHUTBA_CONTEXT}

Arabic Live Transcript:
{arabic_text}

French Translation:
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "qwen2.5:3b",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 200,
            },
        },
        timeout=120,
    )

    data = response.json()

    return data.get("response", "")