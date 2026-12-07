"""암호 입력 중 실수를 막기 위한 키보드 상태 읽기 (Windows).

- caps_lock_on(): Caps Lock이 켜져 있으면 True
- input_mode(hwnd): 영어 외 글자가 입력되는 상태면 그 입력 언어 코드(예: 'ko', 'ja', 'ru-RU'), 아니면 None
    * 한국어·일본어·중국어 IME: '한글'·'ひらがな'·'中文' 같은 고유 문자 모드가 켜져 있을 때만
    * 러시아어·그리스어·아랍어처럼 라틴 문자가 아닌 자판: 자판이 선택돼 있으면 항상
    * 독일어·프랑스어처럼 라틴 문자 자판은 영어처럼 취급 (경고하지 않음)
Windows가 아니거나 읽지 못하면 None을 돌려줍니다(표시만 안 할 뿐 동작에는 영향 없음).
"""
from __future__ import annotations

import locale
import sys

import i18n

_WIN = sys.platform == "win32"

# IME로 고유 문자를 넣는 언어(주 언어 ID): 고유 문자 모드일 때만 경고
_IME_LANGS = {0x12: "ko", 0x11: "ja", 0x04: "zh"}
# 라틴 문자가 아닌 자판(주 언어 ID): 선택돼 있으면 경고
_NON_LATIN = {
    0x01, 0x02, 0x08, 0x0D, 0x19, 0x1E, 0x20, 0x22, 0x23, 0x29, 0x2B, 0x2F, 0x37, 0x39, 0x3F,
    0x40, 0x44, 0x45, 0x46, 0x47, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E, 0x50, 0x51, 0x53,
    0x54, 0x55, 0x5A, 0x5B, 0x61, 0x63, 0x65,
}
IME_CMODE_NATIVE = 0x0001
WM_IME_CONTROL = 0x0283
IMC_GETCONVERSIONMODE = 0x0001

if _WIN:
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _imm32 = ctypes.WinDLL("imm32", use_last_error=True)
    _user32.GetKeyState.restype = ctypes.c_short
    _user32.GetKeyboardLayout.restype = ctypes.c_void_p
    _user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _user32.SendMessageW.restype = ctypes.c_ssize_t
    _imm32.ImmGetContext.argtypes = [wintypes.HWND]
    _imm32.ImmGetContext.restype = ctypes.c_void_p
    _imm32.ImmReleaseContext.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _imm32.ImmGetConversionStatus.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
                                              ctypes.POINTER(wintypes.DWORD)]
    _imm32.ImmGetDefaultIMEWnd.argtypes = [wintypes.HWND]
    _imm32.ImmGetDefaultIMEWnd.restype = wintypes.HWND


def caps_lock_on() -> bool | None:
    if not _WIN:
        return None
    try:
        return bool(_user32.GetKeyState(0x14) & 1)
    except Exception:
        return None


def _layout_langid(hwnd) -> int | None:
    fg = _user32.GetForegroundWindow() or hwnd
    tid = _user32.GetWindowThreadProcessId(fg, None) if fg else 0
    hkl = _user32.GetKeyboardLayout(tid)
    return (hkl or 0) & 0xFFFF or None


def _ime_native(hwnd) -> bool | None:
    """IME가 고유 문자 모드(한글 등)인지. 같은 프로세스 창이면 ImmGetConversionStatus, 안 되면 IME 창에 묻기."""
    himc = _imm32.ImmGetContext(hwnd)
    if himc:
        try:
            conv, sent = wintypes.DWORD(), wintypes.DWORD()
            if _imm32.ImmGetConversionStatus(himc, ctypes.byref(conv), ctypes.byref(sent)):
                return bool(conv.value & IME_CMODE_NATIVE)
        finally:
            _imm32.ImmReleaseContext(hwnd, himc)
    ime = _imm32.ImmGetDefaultIMEWnd(hwnd)
    if ime:
        return bool(_user32.SendMessageW(ime, WM_IME_CONTROL, IMC_GETCONVERSIONMODE, 0) & IME_CMODE_NATIVE)
    return None


def classify(langid: int | None, native: bool | None) -> str | None:
    """자판 언어 ID와 IME 모드로 경고할 입력 언어 코드를 정합니다(테스트하기 쉽게 따로 둠)."""
    if not langid:
        return None
    primary = langid & 0x3FF
    tag = locale.windows_locale.get(langid, f"0x{langid:04x}")
    if primary in _IME_LANGS:
        return (i18n.match(tag) or _IME_LANGS[primary]) if native else None
    if primary in _NON_LATIN:
        return i18n.match(tag) or tag.replace("_", "-")
    return None


def input_mode(hwnd=None) -> str | None:
    if not _WIN:
        return None
    try:
        langid = _layout_langid(hwnd)
        native = _ime_native(hwnd) if langid and (langid & 0x3FF) in _IME_LANGS else None
        return classify(langid, native)
    except Exception:
        return None


def language_name(code: str) -> str:
    if code == "ko" and i18n.current() == "ko":
        return "한글"  # 한국어 화면에서는 익숙한 '한글 입력 모드'로
    return i18n.LANGUAGES.get(code, code)
