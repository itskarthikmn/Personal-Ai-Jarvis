# Personal-Ai-Jarvis
Jarvis AI Assistant is a desktop-based smart assistant interface built using Python, JavaScript, HTML/CSS, and the Eel library.

## Face unlock setup

Face photos and the trained face model are not included in this repository. To set up face unlock on your own computer, run these from the project folder:

1. `python backend/auth/sample.py` to capture photos of your face into `backend/auth/samples`.
2. `python backend/auth/trainer.py` to train the model, saved as `backend/auth/trainer/trainer.yml`.

Both folders are ignored by Git, so your face data is never committed.
