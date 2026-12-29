"""Controls this computer: volume, brightness, screenshots, lock and shutdown."""
import ctypes
import os
import re
import subprocess
from datetime import datetime

STEP = 10
SHUTDOWN_DELAY = 30  # seconds, leaves time to say "cancel shutdown"

_NUMBER = r"(\d{1,3})\s*(?:%|percent)?"
LEVEL = r"(?:volume|sound|brightness)"
SET = re.compile(rf"^(?:set|change|turn|put|make)?\s*(?:the\s+)?({LEVEL})\s+(?:up\s+|down\s+)?(?:to|at)?\s*{_NUMBER}\W*$", re.IGNORECASE)
UP = re.compile(rf"^(?:(?:turn|put)\s+up|increase|raise)\s+(?:the\s+)?({LEVEL})\W*$|^(?:turn\s+|put\s+)?(?:the\s+)?({LEVEL})\s+up\W*$", re.IGNORECASE)
DOWN = re.compile(rf"^(?:(?:turn|put)\s+down|decrease|reduce|lower)\s+(?:the\s+)?({LEVEL})\W*$|^(?:turn\s+|put\s+)?(?:the\s+)?({LEVEL})\s+down\W*$", re.IGNORECASE)
MUTE = re.compile(r"^mute(?:\s+(?:the\s+)?(?:volume|sound|computer|laptop|pc))?\W*$", re.IGNORECASE)
UNMUTE = re.compile(r"^un\s?-?mute(?:\s+(?:the\s+)?(?:volume|sound|computer|laptop|pc))?\W*$", re.IGNORECASE)
SCREENSHOT = re.compile(r"^(?:(?:take|capture)\s+)?(?:an?\s+)?screen\s?shot\W*$", re.IGNORECASE)
_MACHINE = r"(?:\s+(?:the|my|this))?(?:\s+(?:computer|laptop|pc|system|screen))?\W*$"
LOCK = re.compile(r"^lock" + _MACHINE, re.IGNORECASE)
CANCEL = re.compile(r"^(?:cancel|stop|abort)\s+(?:the\s+)?(?:shut\s?down|restart|reboot)\W*$", re.IGNORECASE)
SHUTDOWN = re.compile(r"^(?:shut\s?down|turn\s+off|power\s+off)" + _MACHINE, re.IGNORECASE)
RESTART = re.compile(r"^(?:restart|reboot)" + _MACHINE, re.IGNORECASE)


def _run(*command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=20,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode != 0:
        raise OSError(result.stderr.strip() or "The command failed")
    return result.stdout.strip()


def _speakers():
    from pycaw.pycaw import AudioUtilities
    return AudioUtilities.GetSpeakers().EndpointVolume


def get_volume():
    return round(_speakers().GetMasterVolumeLevelScalar() * 100)


def set_volume(percent):
    speakers = _speakers()
    speakers.SetMasterVolumeLevelScalar(percent / 100, None)
    speakers.SetMute(percent == 0, None)


def set_mute(muted):
    _speakers().SetMute(muted, None)


def _powershell(script):
    return _run("powershell", "-NoProfile", "-NonInteractive", "-Command", "$ErrorActionPreference='Stop'; " + script)


def get_brightness():
    return int(_powershell("(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness | "
                           "Select-Object -First 1).CurrentBrightness"))


def set_brightness(percent):
    _powershell("Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods | Select-Object -First 1 | "
                "Invoke-CimMethod -MethodName WmiSetBrightness "
                f"-Arguments @{{Timeout=[uint32]0; Brightness=[byte]{int(percent)}}} | Out-Null")


def change_level(query):
    """Handle a volume or brightness command. Return what to say, or None if it is not one."""
    match = SET.match(query)
    step = 0
    if match:
        name, target = match.group(1), int(match.group(2))
        if target > 100:
            return "Please say a number from 0 to 100"
    else:
        match = UP.match(query) or DOWN.match(query)
        if not match:
            return None
        name = match.group(1) or match.group(2)
        step = STEP if match.re is UP else -STEP

    is_brightness = name.lower() == "brightness"
    get, change = (get_brightness, set_brightness) if is_brightness else (get_volume, set_volume)
    try:
        if step:
            target = min(100, max(0, get() + step))
        change(target)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"Could not change the {name}: {e}")
        return f"I could not change the {name.lower()} on this computer"
    return f"{'Brightness' if is_brightness else 'Volume'} is {target} percent"


def screenshot(folder=None):
    import pyautogui
    folder = folder or os.path.join(os.path.expanduser("~"), "Pictures", "Jarvis")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, datetime.now().strftime("screenshot %Y-%m-%d %H-%M-%S.png"))
    pyautogui.screenshot(path)
    return path


def lock():
    if not ctypes.windll.user32.LockWorkStation():
        raise OSError("Windows did not lock")


def shutdown(restart=False):
    _run("shutdown", "/r" if restart else "/s", "/t", str(SHUTDOWN_DELAY))


def cancel_shutdown():
    """Return True if a shutdown was cancelled, False if none was planned."""
    try:
        _run("shutdown", "/a")
        return True
    except OSError:
        return False
