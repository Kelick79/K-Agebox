"""Renders the README / intro page screenshots in docs/screens/ from the real GUI code.

Runs on Linux under a virtual X display, so nothing from a personal desktop (file names, paths, taskbar) can appear:
    xvfb-run -a -s "-screen 0 1600x1200x24" python tools/make_screens.py
Needs the packages from requirements-lock.txt and Noto fonts (fonts-noto-core, fonts-noto-cjk).
Windows-only bits are stood in for: Segoe Fluent icons become Unicode symbols, Caps Lock and the IME state are faked.
Run privacy_scan.py on docs/screens afterwards (the tests do this for every tracked file).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screens"
BACKDROP = (221, 220, 215)


def render(shot: str, out: Path) -> None:
    """Runs in a child process: one theme and one language per process."""
    sys.path.insert(0, str(ROOT))
    import customtkinter as ctk
    from PIL import ImageGrab

    import gui
    import keystate

    gui.ICON_LOCK, gui.ICON_UNLOCK = "\U0001F512", "\U0001F513"
    gui.ICON_OK, gui.ICON_ERR = "✓", "⚠"
    gui.ICON_GLOBE = "\U0001F310"
    gui.find_age = lambda: None
    if shot == "warnings":
        keystate.caps_lock_on = lambda: True
        keystate.input_mode = lambda hwnd=None: "ko"

    app = gui.App()
    root = app.root
    root.geometry("+40+40")

    def grab(win) -> None:
        win.update()
        x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
        ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(out)

    def dialogs():
        return [w for w in root.winfo_children() if isinstance(w, ctk.CTkToplevel)]

    def later(ms, fn):
        root.after(ms, fn)

    if shot == "main":
        later(1200, lambda: (grab(root), root.destroy()))
    elif shot == "password":
        later(300, lambda: gui.PasswordDialog(root, confirm=True))
        later(1500, lambda: (grab(dialogs()[0]), root.destroy()))
    elif shot == "wrong":
        later(300, lambda: gui.ResultDialog(root, False, gui.t("res_cannot_open"), gui.t("err_wrong_password")))
        later(1500, lambda: (grab(dialogs()[0]), root.destroy()))
    elif shot == "warnings":
        second = os.environ["SHOT_SECOND"]

        def fill():
            d = dialogs()[0]
            d.e1.insert(0, "pässwörd")
            d.e2.insert(0, second)
            d._refresh()
        later(300, lambda: gui.PasswordDialog(root, confirm=True))
        later(1000, fill)
        later(1800, lambda: (grab(dialogs()[0]), root.destroy()))
    root.mainloop()


def child(shot: str, out: Path, theme: str, lang: str, **extra: str) -> Path:
    env = dict(os.environ, AGEBOX_THEME=theme, AGEBOX_LANG=lang, PYTHONUTF8="1", **extra)
    with tempfile.TemporaryDirectory() as home:  # fresh settings, nothing from this machine
        env.update(HOME=home, APPDATA=home, XDG_CONFIG_HOME=home)
        subprocess.run([sys.executable, __file__, "--child", shot, str(out)], env=env, check=True, cwd=ROOT)
    return out


def side_by_side(paths: list[Path], out: Path, cols: int, pad: int = 16) -> None:
    from PIL import Image
    imgs = [Image.open(p).convert("RGB") for p in paths]
    w, h = max(i.width for i in imgs), max(i.height for i in imgs)
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), BACKDROP)
    for n, im in enumerate(imgs):
        r, c = divmod(n, cols)
        sheet.paste(im, (pad + c * (w + pad), pad + r * (h + pad)))
    sheet.save(out, optimize=True)


def strip(path: Path) -> None:
    """Re-save without any metadata chunks."""
    from PIL import Image
    im = Image.open(path)
    im.load()
    clean = Image.new(im.mode, im.size)
    clean.paste(im)
    clean.save(path, optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        child("main", OUT / "main-light.png", "light", "en")
        child("main", OUT / "main-dark.png", "dark", "en")
        child("password", OUT / "password-dark.png", "dark", "en")
        child("wrong", OUT / "wrong-password.png", "light", "en")
        a = child("warnings", t / "w1.png", "dark", "en", SHOT_SECOND="pässwör")
        b = child("warnings", t / "w2.png", "dark", "en", SHOT_SECOND="pässwörd")
        side_by_side([a, b], OUT / "password-warnings.png", cols=2)
        langs = [child("main", t / f"{c}.png", "light", c) for c in ("en", "ja", "zh-Hans", "de")]
        side_by_side(langs, OUT / "languages.png", cols=2)
    for p in OUT.glob("*.png"):
        strip(p)
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--child":
        render(sys.argv[2], Path(sys.argv[3]))
    else:
        main()
