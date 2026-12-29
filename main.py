import threading

import eel
from backend import settings, worker
from backend import settings_page  # adds the settings screen functions
from backend.auth import recoganize
from backend.command import set_unlocked, speak, watch_reminders, watch_wake_word
from backend.feature import play_assistant_sound

# True while the face check is running
_checking = False


def stop_face_check():
    """End a running face check, for example when the PIN was used instead."""
    while _checking:
        worker.stop.set()
        eel.sleep(0.05)
    worker.stop.clear()


def finish_unlock(message):
    eel.showJarvisMessage(message)
    speak(message)
    eel.hideFaceAuth()
    eel.hideFaceAuthSuccess()

    eel.showJarvisMessage("Access Granted")
    speak("Welcome to Your Assistant")
    set_unlocked(True)
    eel.hideStart()
    play_assistant_sound()


def check_face():
    """Return (True, message) when the face is known, otherwise (False, reason)."""
    matched = threading.Event()
    done = threading.Event()

    def ask_for_blink():
        while not done.is_set():
            if matched.is_set():
                eel.showJarvisMessage("Now blink your eyes")
                return
            eel.sleep(0.05)

    eel.spawn(ask_for_blink)
    try:
        flag = worker.run(recoganize.AuthenticateFace, matched.set, settings.get("face_limit"), worker.stop.is_set)
    except worker.Stopped:
        raise
    except Exception as e:
        print(f"Face unlock error: {e}")
        return False, str(e) if isinstance(e, RuntimeError) else "Face unlock failed"
    finally:
        done.set()
    if flag == 1:
        return True, "Face recognized successfully"
    return False, "Face not recognized. Please try again"


@eel.expose
def has_pin():
    return settings.has_pin()


@eel.expose
def unlock_with_pin(pin):
    ok, reason = settings.check_pin(pin)
    if not ok:
        return reason
    stop_face_check()
    try:
        finish_unlock("PIN accepted")
    except worker.Stopped:
        pass  # the page was opened again
    return ""


@eel.expose
def init():
    global _checking
    set_unlocked(False)
    stop_face_check()
    _checking = True
    try:
        eel.hideLoader()
        eel.showJarvisMessage("Welcome to Jarvis")
        speak("Welcome to Jarvis")

        eel.showJarvisMessage("Recognizing Face…")
        ok, message = check_face()
        if ok:
            finish_unlock(message)
        else:
            eel.showJarvisMessage(message)
            eel.showRetry()
            speak(message)
    except worker.Stopped:
        pass  # the PIN was used, or the page was opened again
    finally:
        _checking = False


def start(wake_event=None):
    eel.init("frontend")
    if wake_event is not None:
        eel.spawn(watch_wake_word, wake_event)
    eel.spawn(watch_reminders)
    play_assistant_sound()
    eel.start("index.html", mode='chrome', size=(900, 700))
