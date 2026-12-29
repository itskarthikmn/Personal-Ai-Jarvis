import os

ASSISTANT_NAME = "jarvis"

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_DIR, "jarvis.db")
COOKIE_PATH = os.path.join(PROJECT_DIR, "backend", "cookie.json")

# added to contact numbers that are saved without a country code
DEFAULT_COUNTRY_CODE = "+91"

# free key from https://console.picovoice.ai, needed for the "jarvis" wake word
PORCUPINE_ACCESS_KEY = os.environ.get("PORCUPINE_ACCESS_KEY", "")

# seconds to look for a known face before giving up
FACE_TIMEOUT = 20
# lower is stricter, 0 is a perfect match
FACE_MATCH_LIMIT = 100
