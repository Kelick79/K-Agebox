"""Collects the license texts of the third-party components bundled in the exe into one file.

Usage: python make_notices.py [output folder]   (default: dist)  ->  THIRD_PARTY_LICENSES.txt
Concatenates the license files of the installed packages (.dist-info), bin/LICENSE-age, the Python and Tcl/Tk
licenses, and THIRD_PARTY_NOTICES.md (texts that the installed packages do not carry, such as Go modules and tkdnd).
Called by build.bat and GitHub Actions; the result is attached to every release.
"""
from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Python packages bundled in the exe (direct and transitive). PyInstaller is listed for its bootloader exception.
PACKAGES = ["zstandard", "customtkinter", "darkdetect", "packaging", "tkinterdnd2", "pillow", "pyinstaller"]
RULE = "=" * 78


def package_licenses(name: str) -> list[tuple[str, str]]:
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return []
    out = []
    for f in dist.files or []:
        parts = [p.lower() for p in f.parts]
        if not parts[0].endswith(".dist-info"):
            continue
        base = parts[-1]
        if base.startswith(("license", "licence", "copying", "notice", "authors")):
            p = Path(f.locate())
            if p.is_file():
                out.append((f"{dist.metadata['Name']} {dist.version} — {f}", p.read_text(encoding="utf-8", errors="replace")))
    return out


def python_licenses() -> list[tuple[str, str]]:
    out = []
    base = Path(sys.base_prefix)
    for cand in [base / "LICENSE.txt", base / "LICENSE", *base.glob("lib/python3*/LICENSE.txt")]:
        if cand.is_file():
            out.append((f"Python {sys.version.split()[0]} — {cand.name}", cand.read_text(encoding="utf-8", errors="replace")))
            break
    for terms in sorted(base.glob("tcl/t*8.*/license.terms")) + sorted(base.glob("tcl/t*9.*/license.terms")):
        out.append((f"{terms.parent.name} — license.terms", terms.read_text(encoding="utf-8", errors="replace")))
    return out


def main() -> int:
    outdir = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "dist")
    outdir.mkdir(parents=True, exist_ok=True)
    sections: list[tuple[str, str]] = []
    age = ROOT / "bin" / "LICENSE-age"
    if age.is_file():
        sections.append(("age (bin/age.exe, bin/age-plugin-batchpass.exe) — LICENSE", age.read_text(encoding="utf-8")))
    missing = []
    for name in PACKAGES:
        found = package_licenses(name)
        if not found:
            missing.append(name)
        sections += found
    sections += python_licenses()
    sections.append(("THIRD_PARTY_NOTICES.md", (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")))

    body = [f"agebox third-party licenses\n\nThis file lists the license texts of third-party components "
            f"bundled in agebox.exe and agebox-cli.exe.\n"]
    for title, text in sections:
        body.append(f"{RULE}\n{title}\n{RULE}\n\n{text.strip()}\n")
    dest = outdir / "THIRD_PARTY_LICENSES.txt"
    dest.write_text("\n".join(body), encoding="utf-8")
    print(f"{dest} ({len(sections)} sections)")
    if missing:
        print("license files not found for: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
