import sounddevice as sd
import queue


#device_info = sd.query_devices(None, "input") int(device_info["default_samplerate"]) #4
SAMPLE_RATE =48000
BLOCK_SIZE = 1024
CHANNELS = 1

# shared queue
raw_audio_queue = queue.Queue()


def audio_callback(indata, frames, time, status):
    if status:
        print(status)

    raw_audio_queue.put(indata.copy())


def start_audio_stream():
    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        blocksize=BLOCK_SIZE,
        callback=audio_callback,
    )

    stream.start()

    print("🎤 Audio stream started")

    return stream