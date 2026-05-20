from collections import deque
import numpy as np

SAMPLE_RATE = 16000
BUFFER_SECONDS = 15

rolling_audio_buffer = deque(maxlen=SAMPLE_RATE * BUFFER_SECONDS)


def append_audio(chunk):
    chunk = chunk.flatten()

    for sample in chunk:
        rolling_audio_buffer.append(sample)



def get_audio_buffer():
    return np.array(rolling_audio_buffer, dtype=np.float32)