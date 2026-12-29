import eel
from backend.auth import recoganize
from backend.feature import *
from backend.command import set_unlocked, speak

def start():
    eel.init("frontend")
    play_assistant_sound()

    @eel.expose
    def init():
        set_unlocked(False)
        eel.hideLoader()
        eel.showJarvisMessage("Welcome to Jarvis")
        speak("Welcome to Jarvis")

        eel.showJarvisMessage("Ready for Face Authentication")
        speak("Ready for Face Authentication")

        eel.showJarvisMessage("Recognizing Face…")
        try:
            flag = recoganize.AuthenticateFace()
        except Exception as e:
            print(f"Face unlock error: {e}")
            message = str(e) if isinstance(e, RuntimeError) else "Face unlock failed"
            eel.showJarvisMessage(message)
            speak(message)
            eel.showRetry()
            return

        if flag == 1:
            set_unlocked(True)
            eel.showJarvisMessage("Face Match Found")
            speak("Face recognized successfully")
            eel.hideFaceAuth()
            eel.hideFaceAuthSuccess()

            eel.showJarvisMessage("Access Granted")
            speak("Welcome to Your Assistant")
            eel.hideStart()
            play_assistant_sound()
        else:
            eel.showJarvisMessage("Face not recognized. Please try again")
            speak("Face not recognized. Please try again")
            eel.showRetry()

    eel.start("index.html", mode='chrome', size=(900, 700))

