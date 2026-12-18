from __future__ import annotations

import ctypes
import os
import msvcrt
import threading
from ctypes import wintypes


if os.name != "nt":
    raise OSError("Bu klavye motoru yalnızca Windows üzerinde çalışır.")

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_SendInput = _user32.SendInput
_SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
_SendInput.restype = wintypes.UINT


KEYS: dict[str, int] = {}
for character in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    KEYS[character] = ord(character)
KEYS.update(
    {
        "SPACE": 0x20,
        "ENTER": 0x0D,
        "TAB": 0x09,
        "BACKSPACE": 0x08,
        "ESC": 0x1B,
        "UP": 0x26,
        "DOWN": 0x28,
        "LEFT": 0x25,
        "RIGHT": 0x27,
        "HOME": 0x24,
        "END": 0x23,
        "PAGEUP": 0x21,
        "PAGEDOWN": 0x22,
        "INSERT": 0x2D,
        "DELETE": 0x2E,
    }
)
for number in range(1, 13):
    KEYS[f"F{number}"] = 0x70 + number - 1

EXTENDED_KEYS = {
    KEYS[name]
    for name in ("UP", "DOWN", "LEFT", "RIGHT", "HOME", "END", "PAGEUP", "PAGEDOWN", "INSERT", "DELETE")
}

# msvcrt returns a two-character sequence for function/navigation keys.
SCAN_CODE_NAMES = {
    0x3B: "F1", 0x3C: "F2", 0x3D: "F3", 0x3E: "F4",
    0x3F: "F5", 0x40: "F6", 0x41: "F7", 0x42: "F8",
    0x43: "F9", 0x44: "F10", 0x85: "F11", 0x86: "F12",
    0x48: "UP", 0x50: "DOWN", 0x4B: "LEFT", 0x4D: "RIGHT",
    0x47: "HOME", 0x4F: "END", 0x49: "PAGEUP", 0x51: "PAGEDOWN",
    0x52: "INSERT", 0x53: "DELETE",
}


def _send(vk: int, key_up: bool) -> None:
    flags = KEYEVENTF_KEYUP if key_up else 0
    if vk in EXTENDED_KEYS:
        flags |= KEYEVENTF_EXTENDEDKEY
    event = INPUT(
        type=INPUT_KEYBOARD,
        ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0),
    )
    sent = _SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
    if sent != 1:
        error = ctypes.get_last_error()
        raise ctypes.WinError(error)


class KeyboardInjector:
    """Keep exactly one injected virtual key held at a time."""

    def __init__(self) -> None:
        self._current_key: str | None = None
        self._current_vk: int | None = None
        self._lock = threading.Lock()
        self._closed = False

    def set_key(self, key_name: str) -> None:
        normalized = key_name.strip().upper()
        if normalized not in KEYS:
            raise ValueError(f"Desteklenmeyen klavye tuşu: {key_name}")
        vk = KEYS[normalized]
        with self._lock:
            if self._closed:
                raise RuntimeError("Klavye motoru kapatılmış.")
            if self._current_vk == vk:
                return
            if self._current_vk is not None:
                _send(self._current_vk, key_up=True)
                self._current_vk = None
                self._current_key = None
            _send(vk, key_up=False)
            self._current_vk = vk
            self._current_key = normalized

    def release(self) -> None:
        with self._lock:
            if self._current_vk is not None:
                try:
                    _send(self._current_vk, key_up=True)
                finally:
                    self._current_vk = None
                    self._current_key = None

    def close(self) -> None:
        self.release()
        with self._lock:
            self._closed = True


def read_training_key() -> str | None:
    """Read one console key without requiring Enter. ESC cancels."""
    first = msvcrt.getwch()
    if first == "\x1b":
        return None
    if first in ("\x00", "\xe0"):
        scan_code = ord(msvcrt.getwch())
        key_name = SCAN_CODE_NAMES.get(scan_code)
        if key_name is None:
            print("Desteklenmeyen özel tuş. Harf, rakam, F1-F12 veya yön tuşu deneyin.")
            return read_training_key()
        return key_name

    if first in ("\r", "\n"):
        return "ENTER"
    if first == "\t":
        return "TAB"
    if first == "\b":
        return "BACKSPACE"
    if first == " ":
        return "SPACE"

    upper = first.upper()
    if len(upper) == 1 and upper in KEYS:
        return upper

    print("Desteklenmeyen tuş. Harf, rakam, boşluk, Enter, Tab, F1-F12 veya yön tuşu deneyin.")
    return read_training_key()
