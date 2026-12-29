"""Control WhatsApp Desktop by button name, using Windows UI Automation."""
import ctypes
import os
import time
import uuid
from urllib.parse import quote

import comtypes.client
import pyautogui

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen import UIAutomationClient as UIA

from backend import worker
from backend.config import WHATSAPP_BUTTONS

WINDOW_CLASS = "WinUIDesktopWin32WindowClass"
OPEN_TIMEOUT = 25


class WhatsAppError(Exception):
    """The message is safe to read out to the user."""


def _automation():
    return comtypes.client.CreateObject(UIA.CUIAutomation, interface=UIA.IUIAutomation)


def _window(uia):
    windows = uia.GetRootElement().FindAll(
        UIA.TreeScope_Children, uia.CreatePropertyCondition(UIA.UIA_ClassNamePropertyId, WINDOW_CLASS))
    for i in range(windows.Length):
        window = windows.GetElement(i)
        if "whatsapp" in (window.CurrentName or "").lower():
            return window
    return None


def _find_button(uia, name):
    window = _window(uia)
    if window is None:
        return None
    condition = uia.CreateAndCondition(
        uia.CreatePropertyCondition(UIA.UIA_ControlTypePropertyId, UIA.UIA_ButtonControlTypeId),
        uia.CreatePropertyCondition(UIA.UIA_NamePropertyId, name))
    return window.FindFirst(UIA.TreeScope_Descendants, condition) or None


def _text(element):
    pattern = element.GetCurrentPattern(UIA.UIA_TextPatternId)
    if not pattern:
        return ""
    text = pattern.QueryInterface(UIA.IUIAutomationTextPattern).DocumentRange.GetText(-1)
    return " ".join((text or "").split())


def _find_draft(uia, text):
    """Return the text box that holds exactly this text, if there is one."""
    window = _window(uia)
    if window is None:
        return None
    boxes = window.FindAll(
        UIA.TreeScope_Descendants, uia.CreatePropertyCondition(UIA.UIA_ControlTypePropertyId, UIA.UIA_EditControlTypeId))
    wanted = " ".join(text.split())
    for i in range(boxes.Length):
        if _text(boxes.GetElement(i)) == wanted:
            return boxes.GetElement(i)
    return None


def _wait(find, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        worker.check_stop()
        try:
            found = find()
        except comtypes.COMError:
            found = None  # the page changed while it was being read
        if found:
            return found
        time.sleep(0.4)
    return None


def _click(button):
    worker.check_stop()
    pattern = button.GetCurrentPattern(UIA.UIA_InvokePatternId)
    pattern.QueryInterface(UIA.IUIAutomationInvokePattern).Invoke()


def _open_chat(uia, phone, draft):
    """Open the chat with this draft and return its text box.

    When a number is not on WhatsApp the previous chat stays open. Waiting for
    the draft to appear proves that the right chat is the one on screen.
    """
    if _find_draft(uia, draft):
        raise WhatsAppError("That text is already typed in an open chat. Please clear it first")
    os.startfile(f"whatsapp://send?phone={phone}&text={quote(draft)}")

    def find():
        _bring_to_front(uia)
        return _find_draft(uia, draft)

    box = _wait(find, OPEN_TIMEOUT)
    if box is None:
        raise WhatsAppError("I could not open that chat, so I did nothing. Check the number in WhatsApp")
    return box


def _bring_to_front(uia):
    """A window hidden behind others stops updating, so keep it in front."""
    window = _window(uia)
    if window is None:
        return
    handle = window.CurrentNativeWindowHandle
    user32 = ctypes.windll.user32
    if user32.GetForegroundWindow() == handle:
        return
    if user32.IsIconic(handle):
        user32.ShowWindow(handle, 9)  # restore a minimized window
    # Windows only lets a program change the front window after a key press
    pyautogui.press("alt")
    user32.SetForegroundWindow(handle)


def _focus(uia, box):
    """Return True only when the keyboard is really in this text box."""
    for _ in range(5):
        try:
            _bring_to_front(uia)
            box.SetFocus()
            time.sleep(0.3)
            if uia.CompareElements(uia.GetFocusedElement(), box):
                return True
        except comtypes.COMError:
            time.sleep(0.3)
    return False


def _clear(uia, box, draft):
    if _focus(uia, box):
        pyautogui.hotkey("ctrl", "a")
        pyautogui.press("backspace")
        time.sleep(0.3)
    if _find_draft(uia, draft):
        raise WhatsAppError("I could not prepare the call, so I did nothing")


def send_message(phone, message):
    uia = _automation()
    box = _open_chat(uia, phone, message)
    button = _find_button(uia, WHATSAPP_BUTTONS["message"])
    if button:
        _click(button)
    elif _focus(uia, box):
        pyautogui.press("enter")
    else:
        raise WhatsAppError("I could not press send. Your message is typed but not sent")
    if _wait(lambda: not _find_draft(uia, message), 10) is None:
        raise WhatsAppError("I could not confirm that the message was sent. Please check WhatsApp")


def start_call(phone, kind):
    uia = _automation()
    marker = "jarvis-" + uuid.uuid4().hex[:8]
    box = _open_chat(uia, phone, marker)
    _clear(uia, box, marker)
    name = WHATSAPP_BUTTONS[kind]
    button = _wait(lambda: _find_button(uia, name), 12)
    if button is None:
        raise WhatsAppError(f"I could not find the {name.lower()} button")
    _click(button)
