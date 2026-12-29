# Personal-Ai-Jarvis
Jarvis AI Assistant is a desktop-based smart assistant interface built using Python, JavaScript, HTML/CSS, and the Eel library.

## Setup

Needs Windows, Google Chrome, a microphone and a webcam. Tested with Python 3.9. Run these from the project folder:

```
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m backend.db
```

Then set up face unlock (below) and start Jarvis with `python run.py`. Commands stay locked until your face is recognized.

## Database

Jarvis uses SQLite, in a local file called `jarvis.db` that Git ignores. It is created automatically with a few websites. Add your own entries like this:

```
python -m backend.db add-app "vs code" "C:\path\to\Code.exe"
python -m backend.db add-site "my site" "https://example.com"
python -m backend.db add-contact "name" "9876543210"
```

Numbers without a country code get `+91`. Change this in `backend/config.py`.

## Optional features

- **Wake word ("Jarvis"):** get a key from https://console.picovoice.ai, run `setx PORCUPINE_ACCESS_KEY "your-key"`, then open a new terminal. The Jarvis window must be in focus.
- **AI chat:** save your HuggingChat login cookies as `backend/cookie.json`. See https://github.com/Soulter/hugging-chat-api. Never commit this file.

## Commands

- `open notepad`, `open youtube`
- `play believer on youtube`
- `send message to <name>`, `call <name>`, `video call <name>` (needs WhatsApp Desktop in English). If the name is not an exact match, Jarvis asks you to confirm first
- Anything else goes to AI chat

## Face unlock setup

Face photos and the trained face model are not included in this repository. To set up face unlock on your own computer, run these from the project folder:

1. `python backend/auth/sample.py` to capture photos of your face into `backend/auth/samples`.
2. `python backend/auth/trainer.py` to train the model, saved as `backend/auth/trainer/trainer.yml`.

Both folders are ignored by Git, so your face data is never committed.
