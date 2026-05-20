import time
import numpy as np

# import YOUR module
from audio import start_audio_stream, raw_audio_queue

def main():
    print("🎤 Starting audio test...")

    stream = start_audio_stream()

    print("✅ Stream started")
    print("🎙️ Speak into microphone...\n")

    try:
        while True:
            if not raw_audio_queue.empty():
                chunk = raw_audio_queue.get()

                # basic debug info
                volume = np.linalg.norm(chunk)

                print(f"📦 chunk shape: {chunk.shape} | 🔊 volume: {volume:.4f}")

            time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n🛑 Stopping test...")

        stream.stop()
        stream.close()


if __name__ == "__main__":
    main()