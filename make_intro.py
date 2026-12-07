"""Builds the app intro page (one self-contained HTML file). build.bat and the release workflow call it.

It embeds (base64) the version from version.py, that version's CHANGELOG.md section, the assets/agebox.png icon
and the docs/screens/*.png screenshots, so the page opens anywhere without other files.
Usage: python make_intro.py [output folder]   (default: dist)  ->  agebox-intro-v<version>.html
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import re
import sys
from pathlib import Path

from version import AUTHOR, __version__ as VER
from i18n import LANGUAGES

ROOT = Path(__file__).resolve().parent


def b64(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def changelog_section(ver: str) -> tuple[str, list[str]]:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## v{re.escape(ver)}(.*?)$(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return "", []
    head = m.group(1).strip()
    items = [html.escape(l[2:].strip()) for l in m.group(2).splitlines() if l.startswith("- ")]
    items = [re.sub(r"`([^`]+)`", r"<code>\1</code>", i) for i in items]
    return head, items


def screen(name: str, caption: str) -> str:
    p = ROOT / "docs" / "screens" / name
    if not p.is_file():
        return ""
    return f'<figure class="shot"><img src="{b64(p)}" alt="{caption}"><figcaption>{caption}</figcaption></figure>'


def build(out_dir: Path) -> Path:
    icon = b64(ROOT / "assets" / "agebox.png")
    head, items = changelog_section(VER)
    today = dt.date.today().isoformat()
    changes = "".join(f"<li>{i}</li>" for i in items) or "<li>No changelog entry.</li>"
    langs = "".join(f'<div class="lang{" def" if c == "en" else ""}"><b>{html.escape(n)}</b>'
                    f'<span>{c}{" · default" if c == "en" else ""}</span></div>' for c, n in LANGUAGES.items())

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="{AUTHOR}">
<title>agebox v{VER}</title>
<link rel="icon" href="{icon}">
<style>
  :root {{
    --bg:#F3F2EE; --card:#fff; --ink:#161A22; --muted:#686C75; --line:#DDDCD6;
    --brass:#A8762A; --brass2:#D6A74F; --gun:#1A2030; --gun2:#0E121B;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font-family:Pretendard,"Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif; line-height:1.65; }}
  a {{ color:var(--brass); }}
  code {{ font-family:Consolas,"D2Coding",monospace; background:#ECEAE3; padding:1px 6px; border-radius:5px; font-size:.92em; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 28px; }}
  header.hero {{ background:radial-gradient(1200px 500px at 80% -10%, #2A3550 0%, var(--gun) 45%, var(--gun2) 100%);
                color:#EDEDE9; padding:56px 0 64px; border-bottom:4px solid var(--brass); }}
  .hero .top {{ display:flex; align-items:center; gap:22px; }}
  .hero img.icon {{ width:96px; height:96px; filter:drop-shadow(0 10px 24px rgba(0,0,0,.45)); }}
  .hero h1 {{ margin:0; font-size:44px; letter-spacing:-.5px; }}
  .badge {{ display:inline-block; margin-left:10px; padding:3px 10px; border-radius:999px; font-size:14px;
           vertical-align:middle; background:var(--brass2); color:#1A1408; font-weight:700; }}
  .hero p.lead {{ font-size:20px; margin:14px 0 0; color:#D9DBE0; max-width:760px; }}
  .meta {{ margin-top:10px; color:#9EA3AE; font-size:13px; }}
  .tiles {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-top:34px; }}
  .tile {{ background:rgba(255,255,255,.06); border:1px solid rgba(214,167,79,.35); border-radius:14px; padding:16px 18px; }}
  .tile b {{ display:block; font-size:24px; color:var(--brass2); }}
  .tile span {{ font-size:13px; color:#C3C7CF; }}
  section {{ padding:48px 0 8px; }}
  h2 {{ font-size:26px; margin:0 0 6px; }}
  h2 + p.sub {{ margin:0 0 22px; color:var(--muted); }}
  .shots {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
  .shots.small {{ grid-template-columns:1fr 1fr; margin-top:20px; align-items:start; }}
  .shots.small figure.shot img {{ max-width:340px; margin:0 auto; }}
  figure.shot {{ margin:0; background:var(--card); border:1px solid var(--line); border-radius:14px; padding:12px;
                box-shadow:0 8px 24px rgba(20,24,33,.06); }}
  figure.shot img {{ width:100%; display:block; border-radius:8px; }}
  figcaption {{ font-size:13px; color:var(--muted); margin-top:8px; text-align:center; }}
  .cards {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px; }}
  .card h3 {{ margin:0 0 6px; font-size:17px; }}
  .card h3::before {{ content:""; display:inline-block; width:10px; height:10px; border-radius:3px; background:var(--brass);
                     margin-right:8px; vertical-align:middle; }}
  .card p {{ margin:0; color:var(--muted); font-size:14.5px; }}
  ol.steps {{ counter-reset:s; list-style:none; padding:0; display:grid; gap:12px; }}
  ol.steps li {{ counter-increment:s; background:var(--card); border:1px solid var(--line); border-radius:14px;
                padding:16px 18px 16px 64px; position:relative; }}
  ol.steps li::before {{ content:counter(s); position:absolute; left:18px; top:14px; width:32px; height:32px; border-radius:50%;
                        background:var(--gun); color:var(--brass2); font-weight:700; display:grid; place-items:center; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden; }}
  th, td {{ padding:11px 16px; text-align:left; border-bottom:1px solid var(--line); font-size:14.5px; }}
  th {{ background:#ECEAE3; font-weight:700; }}
  td.n {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .note {{ background:#FBF4E4; border:1px solid #E9D3A2; border-radius:14px; padding:16px 20px; }}
  .note li {{ margin:4px 0; }}
  pre {{ background:var(--gun2); color:#E3E6EC; padding:16px 18px; border-radius:12px; overflow:auto; font-size:14px; }}
  ul.log li {{ margin:6px 0; }}
  .langs {{ display:grid; grid-template-columns:repeat(5,1fr); gap:10px; }}
  .lang {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }}
  .lang b {{ display:block; font-size:16px; font-family:"Segoe UI","Malgun Gothic","Yu Gothic UI","Microsoft YaHei UI","Microsoft JhengHei UI",system-ui,sans-serif; }}
  .lang span {{ font-size:12px; color:var(--muted); font-family:Consolas,monospace; }}
  .lang.def {{ border-color:var(--brass); box-shadow:inset 0 0 0 1px var(--brass); }}
  footer {{ margin-top:56px; padding:26px 0 40px; border-top:1px solid var(--line); color:var(--muted); font-size:13px; }}
  @media (max-width:820px) {{ .tiles, .cards, .shots, .shots.small {{ grid-template-columns:1fr 1fr; }} .langs {{ grid-template-columns:repeat(3,1fr); }} }}
  @media (max-width:560px) {{ .tiles, .cards, .shots, .shots.small {{ grid-template-columns:1fr; }} .hero h1 {{ font-size:34px; }} }}
</style>
</head>
<body>
<header class="hero">
  <div class="wrap">
    <div class="top">
      <img class="icon" src="{icon}" alt="agebox icon">
      <div>
        <h1>agebox <span class="badge">v{VER}</span></h1>
        <div class="meta">for Windows · by {AUTHOR} · {today}</div>
      </div>
    </div>
    <p class="lead">A password time capsule for files and folders. It hides not only the contents but <b>the original names and folder structure</b>, and seals or opens with a single drag and drop.</p>
    <div class="tiles">
      <div class="tile"><b>Names too</b><span>Outside, you only see one randomly named file</span></div>
      <div class="tile"><b>{len(LANGUAGES)} languages</b><span>Follows the Windows language, falls back to English</span></div>
      <div class="tile"><b>1 GB in 5 s</b><span>Sealing 1 GB of incompressible data (measured)</span></div>
      <div class="tile"><b>One exe</b><span>No install, runs from anywhere</span></div>
    </div>
  </div>
</header>

<main class="wrap">
  <section>
    <h2>Screens</h2>
    <p class="sub">Follows the Windows light/dark setting automatically. Screenshots are rendered on Linux (<code>tools/make_screens.py</code>), so fonts and icons differ slightly from Windows.</p>
    <div class="shots">
      {screen("main-light.png", "Light theme")}
      {screen("main-dark.png", "Dark theme")}
    </div>
    <div class="shots small">
      {screen("password-dark.png", "Enter the password twice when sealing")}
      {screen("wrong-password.png", "A wrong password is rejected and nothing is left behind")}
    </div>
  </section>

  <section>
    <h2>What it does</h2>
    <p class="sub">Built for speed and for keeping things unreadable from the outside, not for compression ratio.</p>
    <div class="cards">
      <div class="card"><h3>Hides names</h3><p>The result gets a random name like <code>k3v9q2xw7m.age</code>. Original file names, folder structure and individual sizes exist only inside the encryption.</p></div>
      <div class="card"><h3>Proven encryption</h3><p>No home-made cryptography. It uses the official age (v1.3.1, scrypt passphrase mode) as is.</p></div>
      <div class="card"><h3>Fast and light</h3><p>Archiving, compression and encryption run as one stream, so even tens of GB need only about 300 MB of memory.</p></div>
      <div class="card"><h3>Fails safely</h3><p>A wrong password or a tampered file is rejected, and no half-extracted files are left behind.</p></div>
      <div class="card"><h3>Never overwrites</h3><p>If the name already exists, it restores with <code>(1)</code> added. Originals are left untouched.</p></div>
      <div class="card"><h3>No lock-in</h3><p>It is a standard age file, so you can open it without this tool using the official age, zstd and tar.</p></div>
    </div>
  </section>

  <section>
    <h2>Languages</h2>
    <p class="sub">It starts in the Windows display language, or in English if that language is not supported or cannot be detected. A choice made in the top-right list is remembered for next time.</p>
    <div class="langs">{langs}</div>
    <div class="shots" style="grid-template-columns:1fr;margin-top:16px">
      {screen("languages.png", "English · 日本語 · 简体中文 · Deutsch")}
    </div>
    <div class="note" style="margin-top:16px">
      <ul>
        <li><b>Non-English passwords are safe</b>: passwords are normalized to Unicode NFC, so the same characters typed through different input methods count as the same password. ASCII passwords are unchanged and older files still open.</li>
        <li>Right-to-left languages (Arabic, Hebrew) are not included because Tkinter cannot lay them out properly.</li>
        <li>The command line <code>agebox-cli</code> follows the same language and can be changed with e.g. <code>AGEBOX_LANG=ja</code>.</li>
      </ul>
    </div>
  </section>

  <section>
    <h2>Preventing password typos</h2>
    <p class="sub">A mistyped password at sealing time means nobody can open the file, so agebox warns you while you type.</p>
    <div class="cards">
      <div class="card"><h3>Caps Lock warning</h3><p>Shown right under the password field when Caps Lock is on.</p></div>
      <div class="card"><h3>Input mode warning</h3><p>Warns when a Korean, Japanese or Chinese input mode or a non-Latin keyboard such as Russian is active.</p></div>
      <div class="card"><h3>Typed twice, checked live</h3><p>When sealing, it shows whether both fields match as you type and will not seal until they do.</p></div>
    </div>
    <div class="shots" style="grid-template-columns:1fr;margin-top:16px">
      {screen("password-warnings.png", "Passwords differ (left) and match (right), with Caps Lock, input mode and non-English character notices")}
    </div>
  </section>

  <section>
    <h2>How to use</h2>
    <p class="sub">No installation. Put <code>agebox.exe</code> anywhere and run it.</p>
    <ol class="steps">
      <li><b>Seal</b>: drop files or folders on the window (or the exe icon) and enter a password twice. A randomly named <code>.age</code> file appears next to the originals. Dropping several items at once bundles them into one file.</li>
      <li><b>Open</b>: drop a <code>.age</code> file and enter the password. Everything is restored in the same place under the original names.</li>
      <li><b>Buttons</b>: you can also use the Seal files, Seal folder and Open buttons.</li>
      <li><b>Explorer menu</b>: put a shortcut to <code>agebox.exe</code> in the <code>shell:sendto</code> folder to use right-click, Send to, agebox.</li>
    </ol>
  </section>

  <section>
    <h2>Speed</h2>
    <p class="sub">Measured on a Windows 11 PC with the v1.0.0 exe on 2026-12-03. Results vary by PC.</p>
    <table>
      <tr><th>Data</th><th>Seal</th><th>Open</th></tr>
      <tr><td>Small folder (5 MB)</td><td class="n">about 2 s</td><td class="n">about 2 s</td></tr>
      <tr><td>500 MB incompressible</td><td class="n">5.3 s</td><td class="n">3.2 s</td></tr>
      <tr><td>1 GB incompressible</td><td class="n">5.1 s</td><td class="n">8.2 s</td></tr>
    </table>
    <p class="sub" style="margin-top:10px">About 0.6 s of every operation is age turning the password into a key. This step is deliberately slow to make brute-force guessing hard.</p>
  </section>

  <section>
    <h2>Good to know</h2>
    <div class="note">
      <ul>
        <li><b>If you forget the password, nobody can recover the files.</b> A long password of four or more words is recommended.</li>
        <li>From outside, only the approximate total size, the file date and the fact that it is an age file are visible. Random names are hard to tell apart, so keep notes or list the contents with <code>agebox-cli l file.age</code>.</li>
        <li>Originals stay in place after sealing. Delete them yourself if needed.</li>
      </ul>
    </div>
  </section>

  <section>
    <h2>Opening without agebox</h2>
    <p class="sub">All you need is the official age 1.x, zstd and tar.</p>
<pre>age -d -o out.tar.zst k3v9q2xw7m.age      (enter the password)
zstd -d out.tar.zst
tar xf out.tar</pre>
  </section>

  <section>
    <h2>What is new in v{VER} <span style="font-size:15px;color:var(--muted);font-weight:400">{html.escape(head)}</span></h2>
    <ul class="log">{changes}</ul>
  </section>

  <footer>
    agebox v{VER} · by {AUTHOR} · MIT License · encryption: <a href="https://github.com/FiloSottile/age" target="_blank" rel="noopener">age</a> (BSD-3-Clause) · compression: zstd
  </footer>
</main>
</body>
</html>
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"agebox-intro-v{VER}.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist")
