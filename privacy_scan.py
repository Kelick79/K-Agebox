"""파일에 개인 식별 정보가 들어 있는지 검사합니다. 저장소 테스트와 릴리스 빌드(exe, 소개 HTML, 릴리스 노트)가 함께 씁니다.

실행: python privacy_scan.py 파일또는폴더 ...     (걸리면 종료 코드 1)

1) 막을 낱말: 평문으로 두지 않고 SHA-256 해시로만 둡니다(이 파일이 공개되어도 낱말이 드러나지 않게).
   파일을 latin-1과 UTF-16LE로 읽어 소문자 영숫자 덩어리로 자르고, 모든 위치에서 낱말 길이만큼 잘라 해시를 비교합니다.
   붙여 쓴 경로, 이메일, exe 안의 UTF-16 문자열 속에 숨어 있어도 걸립니다.
2) 사용자 폴더 경로: 바이너리에 빌드한 PC의 `C:\\Users\\<이름>` 이나 `/home/<이름>` 이 박혀 있으면 걸립니다.
   GitHub Actions 러너의 공용 계정(runneradmin 등)은 허용합니다.

새 낱말을 막으려면: python -c "import hashlib;print(hashlib.sha256(b'word').hexdigest())" 결과와 길이를 BANNED에 더합니다.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

# (길이, sha256(소문자 낱말))
BANNED = frozenset({
    (10, "1b9846779db4ca80e15dab8153dc9f0eb53f84f9f1c67f965f28fa7bd601f5cf"),
    (6, "7ee8118150e0ce023742beba6f10bf23aabbf0bc2c182f36fd1a6753cd21b4c6"),
    (7, "c1eb8e913000a8eb4e47226e1d8a9626a57c662197d9c051e6cf255d9c0c944f"),
    (7, "a5893a42b82043e945e25fba3ebd7d7d8b803b4bd946a1b8c461f62d6dc808d2"),
})
# 빌드 PC의 사용자 폴더. 러너 공용 계정과 문서 예시용 이름은 허용한다.
USER_PATH = re.compile(r"(?:[a-z]:[\\/]+users[\\/]+|/home/|/users/)([a-z0-9._-]{2,})", re.I)
ALLOWED_USERS = {"runneradmin", "runner", "public", "default", "default user", "all users", "user", "username",
                 "me", "you", "name", "example"}


def _texts(data: bytes) -> tuple[str, str]:
    return data.decode("latin-1"), data.decode("utf-16-le", errors="ignore")


def banned_hit(data: bytes, banned=BANNED) -> bool:
    lengths = sorted({n for n, _ in banned})
    hashes = {h for _, h in banned}
    run_re = re.compile(r"[a-z0-9]{%d,}" % lengths[0])
    for text in _texts(data):
        for run in run_re.findall(text.lower()):
            for n in lengths:
                for i in range(len(run) - n + 1):
                    if hashlib.sha256(run[i:i + n].encode()).hexdigest() in hashes:
                        return True
    return False


def user_paths(data: bytes) -> set[str]:
    found = set()
    for text in _texts(data):
        for m in USER_PATH.finditer(text):
            if m.group(1).lower() not in ALLOWED_USERS:
                found.add(m.group(0))
    return found


def scan(paths: list[Path], check_user_paths: bool = True) -> list[str]:
    problems = []
    files = []
    for p in paths:
        files += [f for f in p.rglob("*") if f.is_file()] if p.is_dir() else [p]
    for f in files:
        data = f.read_bytes()
        if banned_hit(data):
            problems.append(f"{f}: personal word")
        if check_user_paths:
            for hit in sorted(user_paths(data))[:5]:
                problems.append(f"{f}: user folder path {hit!r}")
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    problems = scan([Path(a) for a in argv])
    for line in problems:
        print(line, file=sys.stderr)
    print("privacy scan: " + ("FAILED" if problems else "OK") + f" ({len(argv)} path(s))")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
