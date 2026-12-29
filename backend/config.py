import os

ASSISTANT_NAME = "jarvis"

# language and accent for speech recognition, e.g. en-IN, en-US, hi-IN
SPEECH_LANGUAGE = "en-IN"

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_DIR, "jarvis.db")
MODELS_DIR = os.path.join(PROJECT_DIR, "models")
CHAT_MODEL_PATH = os.path.join(MODELS_DIR, "chat.gguf")

# added to contact numbers that are saved without a country code
DEFAULT_COUNTRY_CODE = "+91"

# 0 to 1. Raise it if Jarvis wakes by mistake, lower it if it misses you
WAKE_THRESHOLD = 0.7

# button names in WhatsApp Desktop. Change these if your WhatsApp is not in English
WHATSAPP_BUTTONS = {"message": "Send", "call": "Voice call", "video call": "Video call"}

# seconds to look for a known face before giving up
FACE_TIMEOUT = 30
# lower is stricter, 0 is a perfect match. The score of each check is printed
# in the terminal. Raise this a little if your own face is refused.
FACE_MATCH_LIMIT = 60
# matching frames needed in a row before unlocking
FACE_MATCH_FRAMES = 5
# how closed the eyes must look to count as a blink, 0 to 1
BLINK_CLOSED = 0.45
BLINK_OPEN = 0.3
