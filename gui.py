"""agebox GUI: 창에 끌어다 놓거나, .exe 아이콘 위에 끌어다 놓으면 됩니다.

- 일반 파일/폴더를 놓으면 → 원본 옆에 무작위이름.age 하나로 잠급니다 (원본은 그대로 둠).
- .age 파일을 놓으면 → 같은 위치에 원래 이름으로 복원합니다.
- 화면 언어는 오른쪽 위에서 고릅니다(처음에는 Windows 표시 언어, 지원하지 않으면 영어). 문장은 locales/ 폴더에 있습니다.
"""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from tkinter import font as tkfont

import customtkinter as ctk

import i18n
import keystate
from i18n import t
from version import AUTHOR, __version__
from core import AgeNotFound, WrongPassword, decrypt_to, default_archive_name, encrypt_paths, find_age

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    _DND = True
except Exception:  # tkinterdnd2가 없으면 버튼과 '아이콘에 끌어놓기'만 사용
    _DND = False

APP = "agebox"
FONT = i18n.font_family()  # 언어에 맞게 App.apply_language()가 바꿉니다
ICON_FONT = "Segoe Fluent Icons" if sys.platform == "win32" else "TkDefaultFont"

# (밝은 테마, 어두운 테마) — 시스템 설정을 따라갑니다. 타임캡슐: 건메탈 + 황동
BG = ("#F3F2EE", "#121419")
CARD = ("#FFFFFF", "#1A1D24")
ZONE = ("#ECEEF2", "#1C2029")
ZONE_HOT = ("#F6ECD6", "#2A2519")
BORDER = ("#D3D6DD", "#333845")
ACCENT = ("#A8762A", "#D6A74F")        # 황동
ACCENT_HOVER = ("#8E6322", "#C4953F")
ON_ACCENT = ("#FFFFFF", "#1A1408")
STEEL = ("#2A3346", "#E3E6EC")         # 건메탈 버튼
STEEL_HOVER = ("#1E2535", "#C9CED8")
ON_STEEL = ("#FFFFFF", "#141821")
TEXT = ("#161A22", "#EDEDE9")
MUTED = ("#686C75", "#9EA3AE")
GHOST_HOVER = ("#E8E9ED", "#252A34")
OK = ("#2E7D4F", "#5BD08A")
ERR = ("#B4471B", "#F0915A")


def asset(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / name


def set_icon(win) -> None:
    ico = asset("agebox.ico")
    if ico.is_file() and os.name == "nt":
        try:
            win.iconbitmap(str(ico))
            win.after(250, lambda: win.iconbitmap(str(ico)))  # CTkToplevel이 기본 아이콘으로 덮어쓰는 것 방지
        except Exception:
            pass


def load_image(size: int):
    try:
        from PIL import Image
        img = Image.open(asset("agebox.png"))
        return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
    except Exception:
        return None

ICON_LOCK, ICON_UNLOCK, ICON_DROP = "", "", ""
ICON_OK, ICON_ERR = "", ""
ICON_GLOBE = "\ue774" if sys.platform == "win32" else "\u25cb"  # Segoe Fluent Icons: Globe


def f(size: int, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


def icon_font(size: int) -> ctk.CTkFont:
    return ctk.CTkFont(family=ICON_FONT, size=size)


def is_locked(p: Path) -> bool:
    return p.is_file() and p.name.lower().endswith(".age")


def reveal(path: Path) -> None:
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", str(path)])
    except Exception:
        pass


def center_on(win: tk.Misc, parent: tk.Misc) -> None:
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    win.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 3)}")


class _Dialog(ctk.CTkToplevel):
    def __init__(self, master, title: str):
        super().__init__(master, fg_color=CARD)
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.transient(master)
        set_icon(self)
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=26, pady=22)

    def show(self, focus=None):
        center_on(self, self.master)
        self.deiconify()
        self.lift()
        self.after(80, lambda: (self.grab_set(), (focus or self).focus_force()))
        self.wait_window()


class PasswordDialog(_Dialog):
    def __init__(self, master, confirm: bool):
        super().__init__(master, t("pw_title_set") if confirm else t("pw_title_enter"))
        self.result: str | None = None
        b = self.body
        ctk.CTkLabel(b, text=ICON_LOCK if confirm else ICON_UNLOCK, font=icon_font(26),
                     text_color=ACCENT).pack(anchor="w")
        ctk.CTkLabel(b, text=t("pw_head_set") if confirm else t("pw_head_enter"),
                     font=f(17, "bold"), text_color=TEXT).pack(anchor="w", pady=(8, 2))
        ctk.CTkLabel(b, text=t("pw_hint_set") if confirm else t("pw_hint_enter"),
                     font=f(12), text_color=MUTED, justify="left", wraplength=320).pack(anchor="w", pady=(0, 14))

        def entry(ph):
            e = ctk.CTkEntry(b, show="•", width=320, height=40, corner_radius=10, font=f(14),
                             placeholder_text=ph, border_color=BORDER, fg_color=ZONE, text_color=TEXT)
            e.pack(fill="x", pady=4)
            return e
        self.e1 = entry(t("pw_placeholder"))
        self.e2 = entry(t("pw_placeholder_confirm")) if confirm else None
        # 두 암호가 같은지 바로 보여 줌 (잠글 때만)
        self.match = ctk.CTkLabel(b, text="", font=f(12, "bold"), height=18, anchor="w") if confirm else None
        if self.match:
            self.match.pack(anchor="w", pady=(2, 0))

        # 입력 상태 경고: Caps Lock, 영어 아닌 입력 모드(한/영 등), 영어 아닌 글자 포함
        self.chips = ctk.CTkFrame(b, fg_color="transparent", height=1)
        self.chips.pack(anchor="w", fill="x")

        def chip(text):
            return ctk.CTkLabel(self.chips, text=text, font=f(12, "bold"), text_color=ACCENT, fg_color=ZONE_HOT,
                                corner_radius=8, height=26, padx=10)
        self.caps_chip = chip("\u21ea  " + t("ind_caps"))
        self.ime_chip = chip("")
        self.nonascii = ctk.CTkLabel(b, text=t("pw_nonascii"), font=f(11), text_color=MUTED, justify="left",
                                     wraplength=320, anchor="w")
        self._state = (None, None, None)
        self._caps_evt = False
        for e in (self.e1, self.e2):
            if e:
                e.bind("<KeyRelease>", self._on_key, add="+")
                e.bind("<KeyPress>", self._on_key, add="+")
                e.bind("<FocusIn>", lambda ev: self._refresh(), add="+")

        self.show_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(b, text=t("pw_show"), variable=self.show_var, command=self._toggle, font=f(12),
                        text_color=MUTED, checkbox_width=18, checkbox_height=18, corner_radius=5,
                        border_width=2, fg_color=ACCENT, hover_color=ACCENT_HOVER).pack(anchor="w", pady=(8, 0))
        self.err = ctk.CTkLabel(b, text="", font=f(12), text_color=ERR, height=20, justify="left",
                                wraplength=320)
        self.err.pack(anchor="w", pady=(4, 0))
        self._chips_anchor = self.err

        btns = ctk.CTkFrame(b, fg_color="transparent")
        btns.pack(fill="x", pady=(6, 0))
        self.ok_btn = ctk.CTkButton(btns, text=t("btn_lock") if confirm else t("btn_unlock_do"), command=self._ok,
                                    height=40, width=110, corner_radius=10, font=f(14, "bold"), fg_color=ACCENT,
                                    hover_color=ACCENT_HOVER, text_color=ON_ACCENT, text_color_disabled=MUTED)
        self.ok_btn.pack(side="right")
        ctk.CTkButton(btns, text=t("btn_cancel"), command=self.destroy, height=40, width=90, corner_radius=10,
                      font=f(14), fg_color="transparent", hover_color=GHOST_HOVER, text_color=MUTED
                      ).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self._short_ok = False
        self._refresh()
        self.after(200, self._poll)
        self.show(focus=self.e1)

    # ---- 입력 상태 ----
    def _on_key(self, event):
        if not keystate._WIN:  # Windows가 아니면 키 이벤트의 상태 비트로 Caps Lock을 읽음
            self._caps_evt = bool(event.state & 0x2)
        self._refresh()

    def _poll(self):
        if not self.winfo_exists():
            return
        self._refresh()
        self.after(250, self._poll)

    def _refresh(self):
        try:
            hwnd = self.focus_get().winfo_id() if self.focus_get() else self.winfo_id()
        except Exception:
            hwnd = None
        caps = keystate.caps_lock_on()
        caps = self._caps_evt if caps is None else caps
        mode = keystate.input_mode(hwnd)
        p1 = self.e1.get()
        p2 = self.e2.get() if self.e2 is not None else None
        non_ascii = any(ord(c) > 127 for c in p1)
        state = (caps, mode, non_ascii)
        if state != self._state:
            self._state = state
            for w in (self.caps_chip, self.ime_chip):
                w.pack_forget()
            if caps:
                self.caps_chip.pack(side="left", padx=(0, 6), pady=(8, 0))
            if mode:
                self.ime_chip.configure(text="\u2328  " + t("ind_ime", name=keystate.language_name(mode)))
                self.ime_chip.pack(side="left", padx=(0, 6), pady=(8, 0))
            if non_ascii:
                self.nonascii.pack(anchor="w", pady=(6, 0), before=self._chips_anchor)
            else:
                self.nonascii.pack_forget()
        if self.match is not None:
            if not p2:
                self.match.configure(text="")
            elif p1 == p2:
                self.match.configure(text="\u2713  " + t("pw_match"), text_color=OK)
            else:
                self.match.configure(text="\u2715  " + t("pw_err_mismatch"), text_color=ERR)
            ready = bool(p1) and p1 == p2
            self.ok_btn.configure(state="normal" if ready else "disabled",
                                  fg_color=ACCENT if ready else BORDER)

    def _toggle(self):
        ch = "" if self.show_var.get() else "•"
        for e in (self.e1, self.e2):
            if e:
                e.configure(show=ch)

    def _ok(self):
        p = self.e1.get()
        if not p:
            self.err.configure(text=t("pw_err_empty"))
            return
        if self.e2 is not None and self.e2.get() != p:
            self.err.configure(text=t("pw_err_mismatch"))
            return
        if self.e2 is not None and len(p) < 8 and not self._short_ok:
            self._short_ok = True
            self.err.configure(text=t("pw_err_short"))
            return
        self.result = p
        self.destroy()


class ResultDialog(_Dialog):
    def __init__(self, master, ok: bool, title: str, detail: str):
        super().__init__(master, APP)
        b = self.body
        ctk.CTkLabel(b, text=ICON_OK if ok else ICON_ERR, font=icon_font(28),
                     text_color=OK if ok else ERR).pack(anchor="w")
        ctk.CTkLabel(b, text=title, font=f(17, "bold"), text_color=TEXT).pack(anchor="w", pady=(8, 4))
        ctk.CTkLabel(b, text=detail, font=f(12), text_color=MUTED, justify="left",
                     wraplength=320).pack(anchor="w")
        ctk.CTkFrame(b, width=320, height=1, fg_color="transparent").pack()  # 최소 너비
        btns = ctk.CTkFrame(b, fg_color="transparent")
        btns.pack(fill="x", pady=(20, 0))
        ok_btn = ctk.CTkButton(btns, text=t("btn_ok"), command=self.destroy, height=38, width=100, corner_radius=10,
                               font=f(13, "bold"), fg_color=ACCENT, hover_color=ACCENT_HOVER,
                               text_color=ON_ACCENT)
        ok_btn.pack(side="right")
        self.bind("<Return>", lambda e: self.destroy())
        self.bind("<Escape>", lambda e: self.destroy())
        self.show(focus=ok_btn)


if _DND:
    class Root(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self):
            super().__init__(fg_color=BG)
            self.TkdndVersion = TkinterDnD._require(self)
            set_icon(self)
else:
    class Root(ctk.CTk):
        def __init__(self):
            super().__init__(fg_color=BG)
            set_icon(self)


class App:
    def __init__(self):
        ctk.set_appearance_mode(os.environ.get("AGEBOX_THEME", "system"))  # light / dark / system
        self.root = Root()
        self.root.geometry("560x500")
        self.root.minsize(520, 440)
        self.busy = False
        self._q: queue.Queue = queue.Queue()
        try:
            self._families = set(tkfont.families(self.root))
        except Exception:
            self._families = set()
        self.choice = i18n.saved_choice()  # 'auto' 또는 언어 코드
        self.wrap = None
        self.apply_language(i18n.resolve())

    # ---- 언어 ----
    def apply_language(self, code: str):
        global FONT
        i18n.set_language(code)
        FONT = i18n.font_family(code, self._families)
        self.root.title(t("window_title"))
        self._build()

    def _lang_labels(self) -> list[tuple[str, str]]:
        sys_code = i18n.system_language() or i18n.DEFAULT
        auto = t("lang_auto", name=i18n.LANGUAGES[sys_code])
        return [(i18n.AUTO, auto)] + list(i18n.LANGUAGES.items())

    def _on_language(self, label: str):
        code = next((c for c, l in self._lang_labels() if l == label), i18n.AUTO)
        if self.busy:  # 작업 중에는 화면을 다시 만들지 않음
            self.lang_menu.set(dict(self._lang_labels())[self.choice])
            self.status.configure(text=t("status_wait"))
            return
        self.choice = code
        i18n.save_choice(code)
        self.apply_language(i18n.resolve(code))

    def _build(self):
        if self.wrap is not None:
            self.wrap.destroy()
        wrap = self.wrap = ctk.CTkFrame(self.root, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=26, pady=(22, 20))

        head = ctk.CTkFrame(wrap, fg_color="transparent")
        head.pack(fill="x")
        self._badge_img = load_image(42)
        if self._badge_img:
            ctk.CTkLabel(head, text="", image=self._badge_img, width=42, height=42).pack(side="left")
        else:
            ctk.CTkLabel(head, text=ICON_LOCK, font=icon_font(18), text_color=ON_ACCENT,
                         fg_color=ACCENT, corner_radius=10, width=42, height=42).pack(side="left")

        labels = self._lang_labels()
        self.lang_menu = ctk.CTkOptionMenu(
            head, values=[l for _, l in labels], command=self._on_language, width=160, height=30,
            corner_radius=8, font=f(12), dropdown_font=f(12), fg_color=ZONE, button_color=ZONE,
            button_hover_color=GHOST_HOVER, text_color=TEXT, dropdown_fg_color=CARD,
            dropdown_hover_color=GHOST_HOVER, dropdown_text_color=TEXT, dynamic_resizing=False)
        self.lang_menu.set(dict(labels)[self.choice])
        self.lang_menu.pack(side="right", anchor="n")
        ctk.CTkLabel(head, text=ICON_GLOBE, font=icon_font(14), text_color=MUTED, width=20
                     ).pack(side="right", anchor="n", padx=(0, 4), pady=(6, 0))

        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="left", padx=(12, 8), fill="x", expand=True)
        name_row = ctk.CTkFrame(titles, fg_color="transparent")
        name_row.pack(anchor="w")
        ctk.CTkLabel(name_row, text="agebox", font=f(20, "bold"), text_color=TEXT, height=26).pack(side="left")
        ctk.CTkLabel(name_row, text=f"v{__version__}", font=f(11, "bold"), text_color=ACCENT, height=18
                     ).pack(side="left", padx=(8, 0), pady=(6, 0))
        tagline = ctk.CTkLabel(titles, text=t("tagline"), font=f(12), text_color=MUTED, justify="left",
                               anchor="w", wraplength=240)
        tagline.pack(anchor="w", fill="x")
        # 남은 너비에 맞춰 줄바꿈 (언어마다 길이가 달라서)
        titles.bind("<Configure>", lambda e: tagline.configure(wraplength=max(120, e.width - 4)))

        # 끌어다 놓는 자리
        self.zone = ctk.CTkFrame(wrap, fg_color=ZONE, corner_radius=18, border_width=2, border_color=BORDER)
        self.zone.pack(fill="both", expand=True, pady=(18, 14))
        inner = ctk.CTkFrame(self.zone, fg_color="transparent")
        inner.place(relx=0.5, rely=0.5, anchor="center")
        self._zone_img = load_image(92)
        zone_icon = (ctk.CTkLabel(inner, text="", image=self._zone_img) if self._zone_img else
                     ctk.CTkLabel(inner, text=ICON_DROP, font=icon_font(40), text_color=ACCENT))
        zone_icon.pack()
        zone_title = ctk.CTkLabel(inner, text=t("drop_here") if _DND else t("pick_below"),
                                  font=f(16, "bold"), text_color=TEXT)
        zone_title.pack(pady=(10, 4))
        zone_sub = ctk.CTkLabel(inner, text=t("drop_sub"), font=f(12), text_color=MUTED, wraplength=420)
        zone_sub.pack()
        if _DND:
            for w in (self.zone, inner, zone_icon, zone_title, zone_sub):
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<Drop>>", self._on_drop)
                w.dnd_bind("<<DropEnter>>", lambda e: self._hot(True))
                w.dnd_bind("<<DropLeave>>", lambda e: self._hot(False))

        row = ctk.CTkFrame(wrap, fg_color="transparent")
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1, 2), weight=1, uniform="b")

        def btn(col, label, cmd, primary=False):
            kw = (dict(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ON_ACCENT) if primary else
                  dict(fg_color=CARD, hover_color=GHOST_HOVER, text_color=TEXT, border_width=1,
                       border_color=BORDER))
            ctk.CTkButton(row, text=label, command=cmd, height=42, corner_radius=11, font=f(13, "bold"),
                          **kw).grid(row=0, column=col, sticky="ew",
                                     padx=(0 if col == 0 else 5, 0 if col == 2 else 5))
        btn(0, t("btn_lock_files"), self._pick_files, primary=True)
        btn(1, t("btn_lock_folder"), self._pick_folder)
        btn(2, t("btn_unlock"), self._pick_locked)

        foot = ctk.CTkFrame(wrap, fg_color="transparent")
        foot.pack(fill="x", pady=(16, 0))
        self.bar = ctk.CTkProgressBar(foot, mode="determinate", height=4, corner_radius=2,
                                      progress_color=BORDER, fg_color=BORDER)
        self.bar.pack(fill="x")
        self.bar.set(0)
        line = ctk.CTkFrame(foot, fg_color="transparent")
        line.pack(fill="x", pady=(6, 0))
        ctk.CTkLabel(line, text=AUTHOR, font=ctk.CTkFont(family=i18n.font_family("en", self._families), size=10),
                     text_color=MUTED, anchor="e", height=22).pack(side="right")
        self.status = ctk.CTkLabel(line, text=t("status_idle"), font=f(12), text_color=MUTED, anchor="w",
                                   height=22)
        self.status.pack(side="left", fill="x", expand=True)

    def _hot(self, on: bool):
        self.zone.configure(fg_color=ZONE_HOT if on else ZONE, border_color=ACCENT if on else BORDER)

    # ---- 입력 ----
    def _on_drop(self, event):
        self._hot(False)
        self.handle([Path(p) for p in self.root.tk.splitlist(event.data)])

    def _pick_files(self):
        fs = filedialog.askopenfilenames(title=t("pick_files_title"))
        if fs:
            self.handle([Path(x) for x in fs], force_lock=True)

    def _pick_folder(self):
        d = filedialog.askdirectory(title=t("pick_folder_title"))
        if d:
            self.handle([Path(d)], force_lock=True)

    def _pick_locked(self):
        fs = filedialog.askopenfilenames(title=t("pick_locked_title"),
                                         filetypes=[(t("filetype_age"), "*.age"), (t("filetype_all"), "*.*")])
        if fs:
            self.handle([Path(x) for x in fs])

    # ---- 처리 ----
    def handle(self, paths: list[Path], force_lock: bool = False):
        if self.busy:
            self.status.configure(text=t("status_wait"))
            return
        paths = [p for p in paths if p.exists()]
        if not paths:
            return
        if not force_lock and all(is_locked(p) for p in paths):
            self._unlock(paths)
        else:
            self._lock(paths)

    def _lock(self, paths):
        pw = PasswordDialog(self.root, confirm=True).result
        if not pw:
            return
        out = default_archive_name([p.resolve() for p in paths])

        def job():
            encrypt_paths(paths, out, pw, log=self._log)
            return out, t("res_locked"), t("res_locked_detail", name=out.name)
        self._run(job)

    def _unlock(self, archives):
        pw = PasswordDialog(self.root, confirm=False).result
        if not pw:
            return

        def job():
            restored = []
            for a in archives:
                self._log(t("log_unlocking_file", name=a.name))
                restored += decrypt_to(a, None, pw, log=self._log)
            names = ", ".join(p.name for p in restored[:5])
            if len(restored) > 5:
                names = t("res_and_more", names=names, n=len(restored) - 5)
            return (restored[0] if restored else None), t("res_unlocked"), names
        self._run(job)

    def _run(self, job):
        self.busy = True
        self.bar.configure(mode="indeterminate", progress_color=ACCENT)
        self.bar.start()

        # 작업 스레드는 Tk를 직접 건드리지 않고 큐에만 넣습니다(교착 방지). 메인 스레드가 큐를 읽습니다.
        def worker():
            try:
                path, title, detail = job()
                self._q.put(("done", (True, title, detail, path)))
            except WrongPassword as e:
                self._q.put(("done", (False, t("res_cannot_open"), str(e), None)))
            except Exception as e:
                self._q.put(("done", (False, t("res_failed"), f"{type(e).__name__}: {e}", None)))
        threading.Thread(target=worker, daemon=True).start()

    def _log(self, s: str):
        self._q.put(("log", s))

    def _pump(self):
        try:
            while True:
                kind, val = self._q.get_nowait()
                if kind == "log":
                    self.status.configure(text=val)
                else:
                    self._done(*val)
        except queue.Empty:
            pass
        self.root.after(80, self._pump)

    def _done(self, ok, title, detail, path):
        self.busy = False
        self.bar.stop()
        self.bar.configure(mode="determinate", progress_color=BORDER)
        self.bar.set(0)
        first = detail.splitlines()[0] if detail else ""
        self.status.configure(text=f"{title}: {first}", text_color=OK if ok else ERR)
        ResultDialog(self.root, ok, title, detail)
        if ok and path:
            reveal(path)

    def run(self, initial: list[Path]):
        try:
            find_age()
        except AgeNotFound as e:
            self.root.after(300, lambda: ResultDialog(self.root, False, t("res_age_missing"), str(e)))
        self.root.after(80, self._pump)
        if initial:
            self.root.after(300, lambda: self.handle(initial))
        self.root.mainloop()


def main():
    App().run([Path(a) for a in sys.argv[1:]])


if __name__ == "__main__":
    main()
