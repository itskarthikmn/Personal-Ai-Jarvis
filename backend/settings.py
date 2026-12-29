"""Choices made on the settings screen, kept in settings.json on this computer."""
import hashlib
import hmac
import json
import os
import secrets
import time

from backend import config

SETTINGS_PATH = os.path.join(config.PROJECT_DIR, "settings.json")
DEFAULTS = {
    "voice": "",  # empty means the default choice
    "language": config.SPEECH_LANGUAGE,
    "face_limit": config.FACE_MATCH_LIMIT,
    "city": "",
}
LANGUAGES = {"en-IN": "English (India)", "en-US": "English (US)", "en-GB": "English (UK)"}
FACE_LIMITS = {45: "Strict", config.FACE_MATCH_LIMIT: "Normal", 75: "Relaxed"}

PIN_TRIES = 5
PIN_WAIT = 60  # seconds to wait after too many wrong PINs


def _load():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data):
    part = SETTINGS_PATH + ".part"
    with open(part, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
    os.replace(part, SETTINGS_PATH)


def get(name):
    return _load().get(name, DEFAULTS[name])


def update(values):
    data = _load()
    data.update({name: values[name] for name in DEFAULTS if name in values})
    _save(data)


def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 200_000).hex()


def has_pin():
    return "pin_hash" in _load()


def set_pin(pin):
    """Save a PIN, or remove it when pin is empty."""
    data = _load()
    for name in ("pin_hash", "pin_salt", "pin_fails", "pin_wait_until"):
        data.pop(name, None)
    if pin:
        data["pin_salt"] = secrets.token_hex(16)
        data["pin_hash"] = _hash(pin, data["pin_salt"])
    _save(data)


def check_pin(pin):
    """Return (True, "") for the right PIN, otherwise (False, reason)."""
    data = _load()
    if "pin_hash" not in data:
        return False, "No PIN is set"
    wait = data.get("pin_wait_until", 0) - time.time()
    # the upper limit keeps a changed clock from locking the user out
    if 0 < wait <= PIN_WAIT:
        return False, f"Too many wrong tries. Wait {int(wait) + 1} seconds"
    if hmac.compare_digest(_hash(str(pin), data["pin_salt"]), data["pin_hash"]):
        data.pop("pin_fails", None)
        data.pop("pin_wait_until", None)
        _save(data)
        return True, ""
    data["pin_fails"] = data.get("pin_fails", 0) + 1
    message = "Wrong PIN"
    if data["pin_fails"] >= PIN_TRIES:
        data["pin_fails"] = 0
        data["pin_wait_until"] = time.time() + PIN_WAIT
        message = f"Too many wrong tries. Wait {PIN_WAIT} seconds"
    _save(data)
    return False, message
