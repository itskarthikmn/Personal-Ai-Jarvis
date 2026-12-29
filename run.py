import multiprocessing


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