"""공식 age Windows 릴리스를 받아 bin/에 넣습니다. build.bat와 GitHub Actions가 부릅니다.

- 받는 곳: https://github.com/FiloSottile/age/releases (아래 AGE_VERSION)
- zip의 SHA-256을 아래 값과 비교해 다르면 아무것도 쓰지 않고 멈춥니다.
- bin/에 age.exe, age-plugin-batchpass.exe, LICENSE-age 를 둡니다. bin/은 git에 넣지 않습니다.
- 이미 있고 해시가 맞으면 다시 받지 않습니다.

age 버전을 올릴 때는 AGE_VERSION, ZIP_SHA256, EXE_SHA256을 함께 고치고 CHANGELOG에 적습니다.
"""
from __future__ import annotations

import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

AGE_VERSION = "v1.3.1"
URL = f"https://github.com/FiloSottile/age/releases/download/{AGE_VERSION}/age-{AGE_VERSION}-windows-amd64.zip"
ZIP_SHA256 = "c56e8ce22f7e80cb85ad946cc82d198767b056366201d3e1a2b93d865be38154"
EXE_SHA256 = {
    "age.exe": "90f5cc37249c06e0b302e476a8a63bcefeecd9437c192b8af33e6ff2d69558dd",
    "age-plugin-batchpass.exe": "2ccb4b7834903202e91f3deec08bfd82e86827ad22e11815f0fbfdf9df61cd50",
}
BIN = Path(__file__).resolve().parent / "bin"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def already_ok() -> bool:
    for name, want in EXE_SHA256.items():
        p = BIN / name
        if not p.is_file() or sha256(p.read_bytes()) != want:
            return False
    return (BIN / "LICENSE-age").is_file()


def main() -> int:
    if already_ok():
        print(f"bin/ already has age {AGE_VERSION} (SHA-256 OK)")
        return 0
    print(f"download {URL}")
    with urllib.request.urlopen(URL, timeout=120) as r:
        data = r.read()
    got = sha256(data)
    if got != ZIP_SHA256:
        print(f"SHA-256 mismatch: expected {ZIP_SHA256}, got {got}", file=sys.stderr)
        return 1
    out: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in [*EXE_SHA256, "LICENSE"]:
            blob = z.read(f"age/{name}")
            if name in EXE_SHA256 and sha256(blob) != EXE_SHA256[name]:
                print(f"SHA-256 mismatch in zip: {name}", file=sys.stderr)
                return 1
            out["LICENSE-age" if name == "LICENSE" else name] = blob
    BIN.mkdir(exist_ok=True)
    for name, blob in out.items():
        (BIN / name).write_bytes(blob)
        print(f"bin/{name}  {sha256(blob)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
