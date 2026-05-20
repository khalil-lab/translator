from faster_whisper import WhisperModel
import numpy as np

print("⏳ Loading Whisper model...")

model = WhisperModel(
    "small",
    compute_type="int8",
)

print("✅ Whisper loaded")



def transcribe(audio_np):
    if len(audio_np) < 16000 * 2:
        return ""

    max_value = np.max(np.abs(audio_np)) + 1e-6

    audio_np = audio_np / max_value

    segments, info = model.transcribe(
        audio_np,
        language="ar",
        beam_size=5,
        vad_filter=False,
    )

    text = " ".join(segment.text for segment in segments)

    return text.strip()