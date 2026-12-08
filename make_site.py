"""Builds the agebox website (GitHub Pages) into a folder. The Pages workflow (.github/workflows/pages.yml) runs it.

The page is static: no scripts, web fonts or third-party requests (a Content-Security-Policy meta tag enforces this).
Sources: site/index.html (template), site/site.css, assets/agebox.png, docs/screens/*.png and CHANGELOG.md.

Usage: python make_site.py [output folder] [--release X.Y.Z]      (default output: _site)
  --release  the latest published release. Download buttons then point straight at its files and the badge shows it.
             Without it (no published release yet) the buttons open the Releases page.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path
from string import Template

from i18n import LANGUAGES
from version import AUTHOR

ROOT = Path(__file__).resolve().parent
REPO = "Kelick79/K-Agebox"
REPO_URL = f"https://github.com/{REPO}"
SITE_URL = "https://kelick79.github.io/K-Agebox"
SPONSOR_URL = "https://github.com/sponsors/Kelick79"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def _inline(text: str) -> str:
    """Markdown subset used in CHANGELOG.md: `code` and **bold**, after HTML escaping."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)


def changelog_sections() -> list[tuple[str, str, list[str], list[str]]]:
    """[(version, heading rest such as '(2026-12-07)', [intro paragraph html], [item html])], newest first."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^## v(\d+\.\d+\.\d+)([^\n]*)\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        body = m.group(3).strip().splitlines()
        items = [_inline(l[2:].strip()) for l in body if l.startswith("- ")]
        intro = [_inline(l.strip()) for l in body if l.strip() and not l.startswith("- ")]
        out.append((m.group(1), m.group(2).strip(), intro, items))
    return out


def _vkey(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def changelog_html(release: str | None) -> str:
    """Released versions only: entries newer than the latest published release are not shown yet."""
    secs = [s for s in changelog_sections() if release is None or _vkey(s[0]) <= _vkey(release)]
    if not secs:
        return "<p>No changes listed yet.</p>"

    def block(sec):
        v, head, intro, items = sec
        p = "".join(f"<p>{i}</p>" for i in intro)
        lis = f"<ul>{''.join(f'<li>{i}</li>' for i in items)}</ul>" if items else ""
        return f'<h3>v{v} <span>{html.escape(head)}</span></h3>{p}{lis}'

    first, rest = secs[:3], secs[3:]
    out = "".join(block(s) for s in first)
    if rest:
        out += '<details class="older"><summary>Older versions</summary>' + "".join(block(s) for s in rest) + "</details>"
    return out


def shot(name: str, caption: str, out: Path) -> str:
    src = ROOT / "docs" / "screens" / name
    if not src.is_file():
        return ""
    (out / "assets" / "screens").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, out / "assets" / "screens" / name)
    w, h = png_size(src)
    cap = html.escape(caption)
    return (f'<figure class="shot"><img src="assets/screens/{name}" alt="{cap}" width="{w}" height="{h}">'
            f"<figcaption>{cap}</figcaption></figure>")


def png_size(p: Path) -> tuple[int, int]:
    head = p.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{p} is not a PNG")
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def build(out: Path, release: str | None) -> Path:
    if release is not None and not VERSION_RE.match(release):
        raise SystemExit(f"--release must look like 1.2.3, got {release!r}")
    if out.exists():
        shutil.rmtree(out)
    (out / "assets").mkdir(parents=True)
    shutil.copyfile(ROOT / "site" / "site.css", out / "assets" / "site.css")
    shutil.copyfile(ROOT / "assets" / "agebox.png", out / "assets" / "agebox.png")

    releases_url = f"{REPO_URL}/releases"
    if release:
        base = f"{REPO_URL}/releases/download/v{release}"
        exe_url, cli_url, sums_url = f"{base}/agebox.exe", f"{base}/agebox-cli.exe", f"{base}/SHA256SUMS.txt"
        badge, exe_note = f"v{release}", f"v{release} · 64-bit"
        download_sub = (f'The latest release is <b>v{release}</b>. '
                        f'Release notes: <a href="{REPO_URL}/releases/tag/v{release}">v{release}</a>.')
    else:
        exe_url = cli_url = sums_url = releases_url
        badge, exe_note = "Windows", "from Releases"
        download_sub = f'Get the files from the <a href="{releases_url}">Releases</a> page.'

    langs = "".join(f'<div class="lang{" def" if c == "en" else ""}"><b>{html.escape(n)}</b>'
                    f'<span>{c}{" · default" if c == "en" else ""}</span></div>' for c, n in LANGUAGES.items())
    values = {
        "author": html.escape(AUTHOR), "site_url": SITE_URL, "repo_url": REPO_URL, "sponsor_url": SPONSOR_URL, "releases_url": releases_url,
        "exe_url": exe_url, "cli_url": cli_url, "sums_url": sums_url,
        "version_badge": badge, "exe_note": exe_note, "download_sub": download_sub,
        "lang_count": str(len(LANGUAGES)), "langs": langs,
        "shot_light": shot("main-light.png", "Light theme", out),
        "shot_dark": shot("main-dark.png", "Dark theme", out),
        "shot_password": shot("password-dark.png", "Enter the password twice when sealing", out),
        "shot_wrong": shot("wrong-password.png", "A wrong password is rejected and nothing is left behind", out),
        "shot_warnings": shot("password-warnings.png", "Passwords differ (left) and match (right), with Caps Lock, "
                              "input mode and non-English character notices", out),
        "shot_languages": shot("languages.png", "English · 日本語 · 简体中文 · Deutsch", out),
        "changelog": changelog_html(release),
    }
    page = Template((ROOT / "site" / "index.html").read_text(encoding="utf-8")).substitute(values)
    (out / "index.html").write_text(page, encoding="utf-8")
    nf = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
          f'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'self\'; img-src \'self\'">'
          f'<title>Not found · agebox</title><link rel="stylesheet" href="{SITE_URL}/assets/site.css"></head>'
          f'<body><main class="wrap"><section><h2>Page not found</h2><p class="sub">'
          f'<a href="{SITE_URL}/">Back to agebox</a></p></section></main></body></html>\n')
    (out / "404.html").write_text(nf, encoding="utf-8")
    print(f"{out}: site built ({'release v' + release if release else 'no published release'})")
    return out


def main(argv: list[str]) -> int:
    release = None
    if "--release" in argv:
        i = argv.index("--release")
        release = (argv[i + 1] if i + 1 < len(argv) else "").strip().removeprefix("v") or None
        argv = argv[:i] + argv[i + 2:]
    build(Path(argv[0]) if argv else ROOT / "_site", release)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
