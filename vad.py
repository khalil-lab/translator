from silero_vad import load_silero_vad, get_speech_timestamps
import torch
import numpy as np

model = load_silero_vad()



def has_speech(audio_chunk, sample_rate=16000):
    if len(audio_chunk) == 0:
        return False

    audio_tensor = torch.tensor(audio_chunk, dtype=torch.float32)

    speech_timestamps = get_speech_timestamps(
        audio_tensor,
        model,
        sampling_rate=sample_rate,
    )

    return len(speech_timestamps) > 0