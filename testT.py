import threading
import queue
import numpy as np
import sounddevice as sd
from collections import deque
from faster_whisper import WhisperModel
import asyncio

# =========================================================
# CONFIG
# =========================================================

SAMPLE_RATE = 16000
BLOCK_SIZE = 320

CHUNK_INTERVAL_SEC = 2.5      # how often we CHECK
CHUNK_SIZE_SEC = 6.0          # how much audio we send
MAX_CHUNK_SEC = 12.0

BUFFER_MAX = 30  # seconds safety buffer

# =========================================================
# MODEL
# =========================================================

whisper = WhisperModel("base", compute_type="int8")
text_queue = queue.Queue()

# =========================================================
# SHARED BUFFERS
# =========================================================

audio_buffer = deque(maxlen=SAMPLE_RATE * BUFFER_MAX)
audio_queue = queue.Queue()

lock = threading.Lock()

# =========================================================
# THREAD 1: MICROPHONE (ONLY CAPTURE)
# =========================================================

def mic_stream():
    print("🎤 Mic started")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=BLOCK_SIZE
    ) as stream:

        while True:
            data, _ = stream.read(BLOCK_SIZE)
            audio = data[:, 0]

            with lock:
                audio_buffer.extend(audio)

# =========================================================
# THREAD 2: CHUNK MANAGER (DECIDES WHAT TO SEND)
# =========================================================

def chunk_manager():

    last_sent_index = 0

    print("🧠 Chunk manager running")

    while True:

        threading.Event().wait(CHUNK_INTERVAL_SEC)

        with lock:
            buffer_list = list(audio_buffer)

        if len(buffer_list) < SAMPLE_RATE * CHUNK_SIZE_SEC:
            continue

        # take last N seconds
        chunk_size = int(SAMPLE_RATE * CHUNK_SIZE_SEC)
        chunk = buffer_list[-chunk_size:]

        audio_queue.put(chunk)

# =========================================================
# THREAD 3: TRANSCRIBER (WHISPER)
# =========================================================

def transcriber():

    print("🧠 Whisper worker running")

    while True:

        chunk = audio_queue.get()

        audio = np.array(chunk, dtype=np.float32)

        print("\n🧠 Transcribing...")

        segments, _ = whisper.transcribe(
            audio,
            language="ar"
        )

        text = "".join(s.text for s in segments).strip()

        print("\n📝 RESULT:")
        print(text)
        text_queue.put(text)

# =========================================================
# START SYSTEM
# =========================================================

threading.Thread(target=mic_stream, daemon=True).start()
threading.Thread(target=chunk_manager, daemon=True).start()
threading.Thread(target=transcriber, daemon=True).start()

threading.Event().wait()