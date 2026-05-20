import threading
import queue
from collections import deque

import numpy as np
import sounddevice as sd
import torch
from faster_whisper import WhisperModel
from scipy.io.wavfile import write

# =========================================================
# CONFIG
# =========================================================

SAMPLE_RATE = 16000
BLOCK_SIZE = 1024

PREBUFFER_SECONDS = 1.5
MAX_CHUNK_SECONDS = 5
SILENCE_LIMIT_SECONDS = 0.7

LANGUAGE = "ar"   # change if needed

# =========================================================
# LOAD SILERO VAD
# =========================================================

vad_model, utils = torch.hub.load(
    repo_or_dir="snakers4/silero-vad",
    model="silero_vad",
    trust_repo=True
)

(get_speech_timestamps, _, _, _, _) = utils

# =========================================================
# LOAD WHISPER
# =========================================================

whisper = WhisperModel(
    "base",
    compute_type="int8"
)

# =========================================================
# SHARED OBJECTS
# =========================================================

audio_queue = queue.Queue()

# always keeps last N seconds
prebuffer = deque(
    maxlen=int(SAMPLE_RATE * PREBUFFER_SECONDS)
)

# =========================================================
# WORKER THREAD
# =========================================================

def transcription_worker():

    while True:

        audio_chunk = audio_queue.get()

        if audio_chunk is None:
            break

        audio_np = np.array(audio_chunk, dtype=np.float32)

        # optional debug save
        write("last_chunk.wav", SAMPLE_RATE, audio_np)

        print("\n🧠 TRANSCRIBING...")

        segments, _ = whisper.transcribe(
            audio_np,
            language=LANGUAGE
        )

        text = "".join([s.text for s in segments]).strip()

        print(f"\n📝 {text}\n")

        audio_queue.task_done()

# =========================================================
# SILERO HELPER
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
# LISTENER THREAD
# =========================================================

def listener():

    speaking = False

    current_chunk = []

    silence_time = 0

    analysis_buffer = []

    print("🎤 Listening...\n")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=BLOCK_SIZE,
    ) as stream:

        while True:

            data, _ = stream.read(BLOCK_SIZE)

            audio = data[:, 0]

            # keep rolling prebuffer
            prebuffer.extend(audio)

            # collect for VAD analysis
            analysis_buffer.extend(audio)

            # analyze every ~1 second
            if len(analysis_buffer) < SAMPLE_RATE:
                continue

            analysis_audio = np.array(
                analysis_buffer[-SAMPLE_RATE:],
                dtype=np.float32
            )

            analysis_buffer = []

            speech_detected = has_speech(analysis_audio)

            # =================================================
            # SPEECH DETECTED
            # =================================================

            if speech_detected:

                if not speaking:

                    speaking = True

                    current_chunk = list(prebuffer)

                    print("▶ SPEECH START")

                current_chunk.extend(analysis_audio)

                silence_time = 0

            # =================================================
            # NO SPEECH
            # =================================================

            else:

                if speaking:

                    current_chunk.extend(analysis_audio)

                    silence_time += 1

                    # convert chunk count -> seconds
                    silence_seconds = silence_time * (
                        len(analysis_audio) / SAMPLE_RATE
                    )

                    chunk_duration = (
                        len(current_chunk) / SAMPLE_RATE
                    )

                    # =========================================
                    # SEND CHUNK
                    # =========================================

                    if (
                        silence_seconds > SILENCE_LIMIT_SECONDS
                        or
                        chunk_duration > MAX_CHUNK_SECONDS
                    ):

                        print("⏹ SENDING CHUNK")

                        audio_queue.put(current_chunk)

                        current_chunk = []

                        speaking = False

                        silence_time = 0

# =========================================================
# MAIN
# =========================================================

worker_thread = threading.Thread(
    target=transcription_worker,
    daemon=True
)

listener_thread = threading.Thread(
    target=listener,
    daemon=True
)

worker_thread.start()
listener_thread.start()

listener_thread.join()