import multiprocessing
import os
import sys

# the desktop shortcut starts Jarvis without a terminal, so keep its messages in a file
if sys.stdout is None or sys.stderr is None:
    LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis.log")
    if __name__ == "__main__":
        open(LOG, "w").close()  # start fresh, then both processes add to the end
    sys.stdout = sys.stderr = open(LOG, "a", encoding="utf-8", buffering=1)


def startJarvis(wake_event):
    print ("Process 1 Starting...")
    from main import start
    start(wake_event)
    
def listenHotword(wake_event):
    print ("Process 2 Starting...")
    from backend.wakeword import listen
    listen(wake_event)
    
if __name__ == "__main__":
    wake_event = multiprocessing.Event()
    process1 = multiprocessing.Process(target=startJarvis, args=(wake_event,))
    process2 = multiprocessing.Process(target=listenHotword, args=(wake_event,))
    process1.start()
    process2.start()
    process1.join()
    
    if process2.is_alive():
        process2.terminate()
        print("Process 2 terminated.")
        process2.join()
        
    print("System is terminated.")