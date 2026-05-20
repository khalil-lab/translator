import threading
import asyncio
import time
import uvicorn

from audio import start_audio_stream, raw_audio_queue
from buffer import append_audio, get_audio_buffer
from vad import has_speech
from asr import transcribe
from llm import translate
import server


last_arabic = ""
last_french = ""


# =========================
# AUDIO THREAD
# =========================
def audio_pipeline():
    start_audio_stream()

    while True:
        chunk = raw_audio_queue.get()

        # speech detection
        if has_speech(chunk.flatten()):
            append_audio(chunk)


# =========================
# PROCESSING THREAD
# =========================
def processing_pipeline():
    global last_arabic
    global last_french

    while True:
        try:
            time.sleep(2)

            audio_np = get_audio_buffer()

            arabic_text = transcribe(audio_np)

            if not arabic_text:
                continue

            # avoid repeating same transcript
            if arabic_text == last_arabic:
                continue

            last_arabic = arabic_text

            print("\n🟢 Arabic:")
            print(arabic_text)

            french_text = translate(arabic_text)

            if not french_text:
                continue

            last_french = french_text

            print("\n🇫🇷 French:")
            print(french_text)

            asyncio.run(server.broadcast(french_text))

        except Exception as e:
            print("❌ Processing error:", e)


# =========================
# MAIN
# =========================
def main():

    threading.Thread(target=audio_pipeline,daemon=True,).start()

    threading.Thread(target=processing_pipeline, daemon=True, ).start()

    print("🚀 Khutba translator running")

    uvicorn.run(
        server.app,
        host="0.0.0.0",
        port=8000,
    )


if __name__ == "__main__":
    main()