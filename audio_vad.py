import torch
import sounddevice as sd
import numpy as np
from collections import deque
from scipy.io.wavfile import write
from faster_whisper import WhisperModel

# ===== SILERO =====
model, utils = torch.hub.load(
    repo_or_dir="snakers4/silero-vad",
    model="silero_vad",
    trust_repo=True
)
(get_speech_timestamps, _, _, _, _) = utils

# ===== WHISPER =====
whisper = WhisperModel("base", compute_type="int8")

SAMPLE_RATE = 16000
BLOCK = 1024

PREBUFFER_SEC = 2
prebuffer = deque(maxlen=SAMPLE_RATE * PREBUFFER_SEC)

recording = []
speaking = False
silence = 0

def process_audio(audio_chunk):
    wav = torch.tensor(audio_chunk)

    speech = get_speech_timestamps(
        wav,
        model,
        sampling_rate=SAMPLE_RATE
    )

    return len(speech) > 0

print("Speak...")

with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=BLOCK) as stream:

    buffer = []

    while True:
        data, _ = stream.read(BLOCK)
        audio = data[:, 0]

        buffer.extend(audio)
        prebuffer.extend(audio)

        # only run VAD every ~1 second of audio
        if len(buffer) < SAMPLE_RATE:
            continue

        chunk = np.array(buffer[-SAMPLE_RATE:], dtype=np.float32)
        buffer = []

        is_speech = process_audio(chunk)

        if is_speech:
            if not speaking:
                speaking = True
                recording = list(prebuffer)
                print("🎤 START")

            recording.extend(chunk)
            silence = 0

        else:
            if speaking:
                silence += 1
                recording.extend(chunk)

                if silence > 2:
                    print("🛑 END")

                    audio_np = np.array(recording, dtype=np.float32)
                    write("temp.wav", SAMPLE_RATE, audio_np)

                    segments, _ = whisper.transcribe("temp.wav")
                    text = "".join([s.text for s in segments])

                    print("\n📝 YOU SAID:")
                    print(text.strip())

                    exit(0)