import sounddevice as sd
import numpy as np

SAMPLE_RATE = 44100
CHUNK = 1024

def callback(indata, frames, time, status):
    if status:
        print("Status:", status)

    # raw audio bytes
    raw_bytes = indata.tobytes()

    # show first part only (otherwise it explodes your terminal)
    print(raw_bytes[:50])

    # optional: show numeric form instead
    # print(np.frombuffer(raw_bytes, dtype=np.int16)[:20])

def main():
    print("Listening to microphone... (Ctrl+C to stop)")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='int16',
        blocksize=CHUNK,
        callback=callback
    ):
        while True:
            sd.sleep(1000)

if __name__ == "__main__":
    main()