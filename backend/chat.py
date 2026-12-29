"""AI chat with a small model that runs on this computer. No account needed."""
import os

from backend import worker
from backend.config import ASSISTANT_NAME, CHAT_MODEL_PATH

SYSTEM_PROMPT = (
    f"You are {ASSISTANT_NAME.capitalize()}, a friendly voice assistant. "
    "Answer in one to three short spoken sentences. Do not use lists or markdown. "
    "You cannot see live information such as news, weather or the time. If you are not sure, say so."
)

_model = None


def is_ready():
    return os.path.exists(CHAT_MODEL_PATH)


def ask(question):
    global _model
    if _model is None:
        # imported here because loading takes a few seconds
        from llama_cpp import Llama
        _model = Llama(CHAT_MODEL_PATH, n_ctx=2048, n_threads=max(1, (os.cpu_count() or 4) // 2 - 2), verbose=False)
    parts = []
    for piece in _model.create_chat_completion(
        [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question[:2000]}],
        max_tokens=160, temperature=0.4, stream=True):
        worker.check_stop()
        parts.append(piece["choices"][0]["delta"].get("content") or "")
    return "".join(parts).strip()
