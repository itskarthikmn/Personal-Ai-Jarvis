"""Listens for "Hey Jarvis" on this computer. No key or account needed."""
import os

from backend.config import MODELS_DIR, WAKE_THRESHOLD

FRAME = 1280  # 80 ms at 16 kHz, the size the model expects


def model_path(name):
    return os.path.join(MODELS_DIR, name)


def load_model():
    from openwakeword.model import Model
    return Model(wakeword_models=[model_path("hey_jarvis_v0.1.onnx")], inference_framework="onnx",
                 melspec_model_path=model_path("melspectrogram.onnx"),
                 embedding_model_path=model_path("embedding_model.onnx"))


def listen(wake_event):
    """Set wake_event every time the wake word is heard."""
    if not os.path.exists(model_path("hey_jarvis_v0.1.onnx")):
        print("Wake word is off: run python -m backend.setup_models")
        return
    import numpy as np
    import pyaudio

    audio = stream = None
    try:
        model = load_model()
        audio = pyaudio.PyAudio()
        stream = audio.open(rate=16000, channels=1, format=pyaudio.paInt16, input=True, frames_per_buffer=FRAME)
        print("Wake word is on: say 'Hey Jarvis'")
        while True:
            frame = np.frombuffer(stream.read(FRAME, exception_on_overflow=False), np.int16)
            if max(model.predict(frame).values()) >= WAKE_THRESHOLD:
                print("Wake word heard")
                wake_event.set()
                model.reset()
    except Exception as e:
        print(f"Wake word stopped: {e}")
    finally:
        if stream is not None:
            stream.close()
        if audio is not None:
            audio.terminate()
