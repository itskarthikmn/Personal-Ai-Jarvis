"""Download the models for wake word, blink check and AI chat (about 1.1 GB).

Run from the project folder: python -m backend.setup_models
"""
import hashlib
import os
import sys

import requests

from backend.config import MODELS_DIR

# file name, address, SHA-256 checksum
MODELS = [
    ("chat.gguf",
     "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
     "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"),
    ("hey_jarvis_v0.1.onnx",
     "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/hey_jarvis_v0.1.onnx",
     "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb"),
    ("melspectrogram.onnx",
     "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/melspectrogram.onnx",
     "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f"),
    ("embedding_model.onnx",
     "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/embedding_model.onnx",
     "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f"),
    ("face_landmarker.task",
     "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
     "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"),
]


def checksum(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(name, url, expected):
    path = os.path.join(MODELS_DIR, name)
    if os.path.exists(path) and checksum(path) == expected:
        print(f"{name}: ready")
        return
    part = path + ".part"
    done = 0
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        with open(part, "wb") as file:
            for block in response.iter_content(1024 * 1024):
                file.write(block)
                done += len(block)
                if total:
                    print(f"\r{name}: {done * 100 // total}%", end="", flush=True)
    print()
    if checksum(part) != expected:
        os.remove(part)
        raise RuntimeError(f"{name} did not download correctly. Please run this again")
    os.replace(part, path)


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    try:
        for model in MODELS:
            download(*model)
    except (requests.RequestException, RuntimeError) as e:
        print(f"Download failed: {e}")
        return 1
    print("All models are ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
