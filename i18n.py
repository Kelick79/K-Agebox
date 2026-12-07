"""agebox 화면 언어 (UI language).

- 문장은 locales/<언어>.py 파일 하나에 하나씩 들어 있습니다. 번역을 고치려면 그 파일의 STRINGS만 고치면 됩니다.
- 어떤 언어 파일에 문장이 빠져 있으면 영어(locales/en.py)로 대신 보여 줍니다.
- 처음에는 Windows 표시 언어를 따라가고, 지원하지 않는 언어이거나 알아내지 못하면 영어로 띄웁니다.
- GUI에서 고른 언어는 %APPDATA%\\agebox\\settings.json에 저장됩니다. 환경변수 AGEBOX_LANG(예: ko, ja, auto)이 가장 우선합니다.
"""
from __future__ import annotations

import json
import locale
import os
import sys
from pathlib import Path

from locales import TABLES

DEFAULT = "en"
AUTO = "auto"

# 선택 목록에 보이는 순서와 그 언어 자신의 이름
LANGUAGES: dict[str, str] = {
    "en": "English",
    "ko": "한국어",
    "ja": "日本語",
    "zh-Hans": "简体中文",
    "zh-Hant": "繁體中文",
    "es": "Español",
    "de": "Deutsch",
    "fr": "Français",
    "pt-BR": "Português (Brasil)",
    "ru": "Русский",
}

# 언어마다 Windows에 기본으로 깔린 글꼴을 씁니다(CJK 글자가 깨지지 않게). 앞에서부터 있는 것을 고릅니다.
FONTS: dict[str, tuple[str, ...]] = {
    "ko": ("Malgun Gothic", "맑은 고딕", "Noto Sans CJK KR", "Apple SD Gothic Neo"),
    "ja": ("Yu Gothic UI", "Meiryo UI", "Meiryo", "Noto Sans CJK JP", "Hiragino Sans"),
    "zh-Hans": ("Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC"),
    "zh-Hant": ("Microsoft JhengHei UI", "Microsoft JhengHei", "Noto Sans CJK TC", "PingFang TC"),
}
LATIN_FONTS = ("Segoe UI", "Noto Sans", "DejaVu Sans", "Helvetica")


def match(tag: str | None) -> str | None:
    """'ko_KR', 'zh-TW', 'pt_PT', 'zh_Hant_HK' 같은 값을 지원 언어 코드로 바꿉니다. 모르면 None."""
    if not tag:
        return None
    t = tag.split(".")[0].split("@")[0].replace("_", "-").lower()
    if t in ("c", "posix", ""):
        return None
    parts = t.split("-")
    lang = parts[0]
    if lang == "zh":
        rest = set(parts[1:])
        return "zh-Hant" if rest & {"hant", "tw", "hk", "mo"} else "zh-Hans"
    if lang == "pt":
        return "pt-BR"  # 포르투갈 포르투갈어 사용자도 읽을 수 있음
    for code in LANGUAGES:
        if code == lang:
            return code
    return None


def system_language() -> str | None:
    """OS 표시 언어. Windows는 표시 언어(UI language), 그 밖에는 LANG 등 환경변수."""
    if sys.platform == "win32":
        try:
            import ctypes
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            code = match(locale.windows_locale.get(langid))
            if code:
                return code
            buf = ctypes.create_unicode_buffer(85)
            if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
                return match(buf.value)
        except Exception:
            return None
        return None
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var)
        if v:
            return match(v.split(":")[0])
    try:
        return match(locale.getlocale()[0])
    except Exception:
        return None


def settings_path() -> Path:
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        base = Path(os.environ["APPDATA"])
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "agebox" / "settings.json"


def _load_settings() -> dict:
    try:
        return json.loads(settings_path().read_text(encoding="utf-8"))
    except Exception:
        return {}


def saved_choice() -> str:
    """사용자가 고른 값: 'auto' 또는 언어 코드."""
    v = _load_settings().get("language", AUTO)
    return v if v == AUTO or v in LANGUAGES else AUTO


def save_choice(choice: str) -> None:
    data = _load_settings()
    data["language"] = choice
    p = settings_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass  # 저장 못 해도 이번 실행에는 적용됨


def resolve(choice: str | None = None) -> str:
    env = os.environ.get("AGEBOX_LANG")
    if env:
        choice = env if env == AUTO else (match(env) or env)
    if choice is None:
        choice = saved_choice()
    if choice in LANGUAGES:
        return choice
    return system_language() or DEFAULT


_current = DEFAULT


def set_language(code: str) -> None:
    global _current
    _current = code if code in LANGUAGES else DEFAULT


def current() -> str:
    return _current


def t(key: str, **kw) -> str:
    s = TABLES.get(_current, {}).get(key)
    if s is None:
        s = TABLES[DEFAULT].get(key, key)
    return s.format(**kw) if kw else s


def font_family(code: str | None = None, available: set[str] | None = None) -> str:
    cands = FONTS.get(code or _current, ()) + LATIN_FONTS
    if available:
        for c in cands:
            if c in available:
                return c
    return cands[0]


set_language(resolve())
