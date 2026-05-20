# Khutba Translator

A lightweight real-time Arabic → French khutba (sermon) translator.

Overview
- Captures live microphone audio (`audio.py`).
- Uses Silero VAD (`vad.py`) to detect speech and a rolling buffer (`buffer.py`).
- Transcribes Arabic using Faster‑Whisper (`asr.py`).
- Sends the Arabic transcript + khutba context to a local LLM via Ollama (`llm.py`).
- Broadcasts French subtitles to connected WebSocket clients (`server.py`).
- Orchestrated by the threaded runner in `main.py`.

Requirements
- Python 3.10+ (3.11 recommended)
- See `requirements.txt` for packages (FastAPI, uvicorn, faster-whisper, silero-vad, torch, etc.)

Quick start (local dev)

1. Create and activate a virtualenv:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Ensure Ollama (or your LLM endpoint) is reachable at the URL configured in `llm.py` (default: `http://host.docker.internal:11434`).

4. Run the translator (starts audio/processing threads + WebSocket server):

```bash
python main.py
```

Server endpoints
- HTTP root: `http://localhost:8000/` (health)
- WebSocket: `ws://localhost:8000/ws` — clients can connect to receive translated French subtitles.

Notes & troubleshooting
- Microphone access: `audio.py` uses `sounddevice` to open the default input device. If you see errors, ensure your OS audio devices are available and `sounddevice` has permissions.
- Models & performance: `asr.py` loads a Whisper model; ensure you have sufficient RAM/CPU/GPU. Consider switching model size in `asr.py`.
- Ollama / LLM: `llm.py` expects a local Ollama-like API. If you use a different endpoint, update `OLLAMA_URL` and request payload accordingly.
- Permissions: if `python -m py_compile` fails due to `__pycache__` permissions, set `PYTHONPYCACHEPREFIX` or fix directory ownership.

Development tips
- To run only the FastAPI server (no audio threads), run:

```bash
uvicorn server:app --host 0.0.0.0 --port 8000
```

- To test transcription and translation without audio, call `asr.transcribe()` and `llm.translate()` from a small script using recorded audio.

License
- MIT-like placeholder. Adjust as needed.
