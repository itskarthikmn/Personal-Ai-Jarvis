import os

ASSISTANT_NAME = "jarvis"

# language and accent for speech recognition, e.g. en-IN, en-US, hi-IN
SPEECH_LANGUAGE = "en-IN"

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_DIR, "jarvis.db")
COOKIE_PATH = os.path.join(PROJECT_DIR, "backend", "cookie.json")

# added to contact numbers that are saved without a country code
DEFAULT_COUNTRY_CODE = "+91"

# free key from https://console.picovoice.ai, needed for the "jarvis" wake word
PORCUPINE_ACCESS_KEY = os.environ.get("PORCUPINE_ACCESS_KEY", "")

# seconds to look for a known face before giving up
FACE_TIMEOUT = 20
# lower is stricter, 0 is a perfect match. The score of each check is printed
# in the terminal. Raise this a little if your own face is refused.
FACE_MATCH_LIMIT = 60
# matching frames needed in a row before unlocking
FACE_MATCH_FRAMES = 5
