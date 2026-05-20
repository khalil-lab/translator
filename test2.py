import threading
import queue
import numpy as np
import sounddevice as sd
import torch
from collections import deque
from faster_whisper import WhisperModel
from pathlib import Path
# Arabic fix
import arabic_reshaper
from bidi.algorithm import get_display

import requests

# =========================================================
# CONFIG (your spec)
# =========================================================

SAMPLE_RATE = 16000
BLOCK_SIZE = 320  # 20ms

MIN_SPEECH_SEC = 4.0
SILENCE_END_SEC = 5.0
MAX_CHUNK_SEC = 12.0

VAD_WINDOW_SEC = 0.5
PREBUFFER_SEC = 2.0

# =========================================================
# SILERO VAD
# =========================================================

vad_model, utils = torch.hub.load(
    "snakers4/silero-vad",
    "silero_vad",
    trust_repo=True
)

(get_speech_timestamps, _, _, _, _) = utils

# =========================================================
# WHISPER
# =========================================================

whisper = WhisperModel("base", compute_type="int8")

# =========================================================
# QUEUE
# =========================================================

audio_queue = queue.Queue()

prebuffer = deque(maxlen=int(SAMPLE_RATE * PREBUFFER_SEC))

# =========================================================
# ARABIC FIX FUNCTION
# =========================================================

def fix_arabic(text: str) -> str:
    try:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except:
        return text
    
# =========================================================
# Load khutba once globally (best performance)
# =========================================================
def load_khutba_text():
    path = Path("context/khutba.txt")
    return path.read_text(encoding="utf-8").strip()
    
KHUTBA_TEXT = load_khutba_text()    







def call_llm(prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
    )
    return response.json()["response"]



# =========================================================
# REFINE
# =========================================================

def refine_with_context(transcript, khutba_context):
    prompt = f"""
You are a real-time Arabic speech-to-text correction system.

CONTEXT:
This is live khutba speech transcription.

IMPORTANT RULE:
The output must contain ONLY what was actually spoken in the transcript.
Do NOT reconstruct the full khutba.
Do NOT copy the khutba text.

The khutba text is ONLY used to:
- help correct misheard words
- help fix missing letters
- guide vocabulary in religious context

TASK:
- Correct transcription errors only
- Do NOT add missing sentences
- Do NOT expand the text
- Keep same meaning as spoken audio

KHUTBA CONTEXT (REFERENCE ONLY):
\"\"\"{khutba_context}\"\"\"

RAW TRANSCRIPTION:
\"\"\"{transcript}\"\"\"

OUTPUT:
Return ONLY the corrected spoken transcription in Arabic, it should match the \"\"\"{transcript}\"\"\" size , no more line no less.
without your remarks , only the text.
"""
    return call_llm(prompt).strip()

# =========================================================
# WORKER (TRANSCRIPTION)
# =========================================================

def worker():

    global KHUTBA_TEXT
    while True:
        chunk = audio_queue.get()
        if chunk is None:
            break

        audio = np.array(chunk, dtype=np.float32)

        print("\n🧠 Transcribing...")

        segments, _ = whisper.transcribe(
            audio,
            language="ar",
            initial_prompt=KHUTBA_TEXT  # 👈 KEY IMPROVEMENT
        )

        text = "".join([s.text for s in segments]).strip()

        # FIX ARABIC DISPLAY
    
        text = refine_with_context(text, KHUTBA_TEXT)
        text = fix_arabic(text)

        print("\n📝 RESULT:")
        print(text)
        print()

        audio_queue.task_done()

# =========================================================
# VAD CHECK
# =========================================================

def has_speech(audio):
    wav = torch.tensor(audio)

    speech = get_speech_timestamps(
        wav,
        vad_model,
        sampling_rate=SAMPLE_RATE
    )

    return len(speech) > 0

# =========================================================
# LISTENER
# =========================================================

def listener():

    buffer = []
    analysis_buffer = []

    speaking = False
    silence_time = 0

    print("🎤 Listening...\n")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=BLOCK_SIZE
    ) as stream:

        while True:

            data, _ = stream.read(BLOCK_SIZE)
            audio = data[:, 0]

            prebuffer.extend(audio)
            buffer.extend(audio)
            analysis_buffer.extend(audio)

            # Run VAD every 0.5s
            if len(analysis_buffer) < int(SAMPLE_RATE * VAD_WINDOW_SEC):
                continue

            window = np.array(analysis_buffer, dtype=np.float32)
            analysis_buffer = []

            speech = has_speech(window)

            chunk_duration = len(buffer) / SAMPLE_RATE

            # =================================================
            # SPEECH START
            # =================================================

            if speech:

                if not speaking:
                    speaking = True
                    buffer = list(prebuffer)
                    silence_time = 0
                    print("▶ SPEECH START")

                buffer.extend(window)
                silence_time = 0

            # =================================================
            # SILENCE
            # =================================================

            else:

                if speaking:

                    buffer.extend(window)
                    silence_time += VAD_WINDOW_SEC

                    chunk_duration = len(buffer) / SAMPLE_RATE

                    should_send = (
                        (silence_time >= SILENCE_END_SEC and chunk_duration >= MIN_SPEECH_SEC)
                        or
                        (chunk_duration >= MAX_CHUNK_SEC)
                    )

                    if should_send:

                        print("⏹ SENDING CHUNK")

                        audio_queue.put(buffer)

                        buffer = []
                        speaking = False
                        silence_time = 0

# =========================================================
# START SYSTEM
# =========================================================

t1 = threading.Thread(target=worker, daemon=True)
t2 = threading.Thread(target=listener, daemon=True)

t1.start()
t2.start()

t2.join()