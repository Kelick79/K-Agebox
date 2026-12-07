"""빌드한 exe에 들어가는 서드파티 구성요소의 라이선스 원문을 한 파일로 모읍니다.

실행: python make_notices.py [출력폴더]   (기본: dist)  ->  THIRD_PARTY_LICENSES.txt
설치된 패키지의 라이선스 파일(.dist-info), bin/LICENSE-age, Python과 Tcl/Tk 라이선스,
THIRD_PARTY_NOTICES.md(Go 모듈, tkdnd 등 설치본에서 찾을 수 없는 원문)를 이어 붙입니다.
build.bat와 GitHub Actions가 부르고, 결과는 릴리스에 함께 올립니다.
"""
from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# exe에 들어가는 파이썬 패키지(직접 의존과 그 의존). PyInstaller는 부트로더 예외 조항 때문에 넣는다.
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
