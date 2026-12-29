"""Runs slow work in the background, so the page and the stop button keep working."""
import threading

import comtypes
import eel

# set when the user presses stop
stop = threading.Event()


class Stopped(Exception):
    """The user pressed stop."""


def check_stop():
    if stop.is_set():
        raise Stopped("Stopped")


def run(function, *args):
    """Run function in a thread and wait for it. The function should watch `stop`."""
    result = {}

    def work():
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)  # for WhatsApp control
        try:
            result["value"] = function(*args)
        except Exception as e:
            result["error"] = e

    check_stop()
    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    while thread.is_alive():
        eel.sleep(0.03)
    check_stop()
    if "error" in result:
        raise result["error"]
    return result["value"]
