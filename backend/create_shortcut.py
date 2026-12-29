"""Put a Jarvis shortcut on the desktop. Run: python -m backend.create_shortcut"""
import os
import sys

import comtypes.client

from backend.config import PROJECT_DIR


def create(folder=None):
    shell = comtypes.client.CreateObject("WScript.Shell", dynamic=True)
    path = os.path.join(folder or shell.SpecialFolders("Desktop"), "Jarvis.lnk")
    # pythonw starts without a terminal window. Messages go to jarvis.log
    python = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    shortcut = shell.CreateShortcut(path)
    shortcut.TargetPath = python
    shortcut.Arguments = "run.py"
    shortcut.WorkingDirectory = PROJECT_DIR
    shortcut.IconLocation = os.path.join(PROJECT_DIR, "frontend", "assets", "img", "logo.ico")
    shortcut.Description = "Start Jarvis"
    shortcut.Save()
    return path


if __name__ == "__main__":
    print("Shortcut created: " + create())
