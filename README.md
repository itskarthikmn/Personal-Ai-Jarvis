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
python -m backend.setup_models
```

Then set up face unlock (below) and start Jarvis with `python run.py`. Commands stay locked until your face is recognized and you blink. This stops a printed photo, but not a video of you, so do not rely on it as strong security.

## Database

Jarvis uses SQLite, in a local file called `jarvis.db` that Git ignores. It is created automatically with a few websites. Add your own entries like this:

```
python -m backend.db add-app "vs code" "C:\path\to\Code.exe"
python -m backend.db add-site "my site" "https://example.com"
python -m backend.db add-contact "name" "9876543210"
```

Numbers without a country code get `+91`. Change this in `backend/config.py`.

## Wake word and AI chat

Both run on your own computer and need no key or account. `python -m backend.setup_models` downloads their models once, about 1.1 GB, into `models`.

- **Wake word:** say "Hey Jarvis", wait for "Listening... speak now", then say the command. If it wakes by mistake or misses you, change `WAKE_THRESHOLD` in `backend/config.py`.
- **AI chat:** a small model, so answers can be wrong, and it has no live information such as news or weather.

Models: [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF), [openWakeWord](https://github.com/dscripka/openWakeWord) (its models are for non-commercial use) and [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker).

## Commands

- `open notepad`, `open youtube`
- `play believer on youtube`
- `send message to <name>`, `call <name>`, `video call <name>` (needs WhatsApp Desktop; if it is not in English, change `WHATSAPP_BUTTONS` in `backend/config.py`). If the name is not an exact match, Jarvis asks you to confirm first
- `what time is it`, `what is the date`
- `weather`, `weather in Mysore`, `weather tomorrow`
- `remind me at 6 pm to call mom`, `remind me in 10 minutes to check the oven`, `set an alarm for 6 am`
- `show my reminders`, `delete all reminders`
- Anything else goes to AI chat

Press **Stop** or Escape to interrupt Jarvis while it is listening, thinking or speaking.

Reminders only sound while Jarvis is running and unlocked. Missed ones are announced the next time you unlock it.

Weather comes from [Open-Meteo](https://open-meteo.com). Only the city name and its location are sent.

## Settings

Press the gear button to change the voice, speech language, face check and weather city, and to manage contacts, apps, websites and reminders. You can also set a backup PIN there, for when the camera can't recognize you. Five wrong PINs lock it for a minute.

Settings are saved in `settings.json`, which Git ignores. The PIN is stored as a hash, not as the number itself. If you forget it, unlock with your face and set a new one, or delete `settings.json`.

## Face unlock setup

Face photos and the trained face model are not included in this repository. To set up face unlock on your own computer, run these from the project folder:

1. `python backend/auth/sample.py` to capture photos of your face into `backend/auth/samples`.
2. `python backend/auth/trainer.py` to train the model, saved as `backend/auth/trainer/trainer.yml`.

Both folders are ignored by Git, so your face data is never committed.
