"""Checks files for personally identifying information. Used by the repository tests and by the release build
(exe, intro page, release notes).

Usage: python privacy_scan.py FILE_OR_FOLDER ...     (exit code 1 when something is found)

1) Banned words are stored only as SHA-256 hashes, so this public file does not reveal them.
   Each file is read as latin-1 and as UTF-16LE, split into lowercase alphanumeric runs, and every substring of a
   banned word's length is hashed and compared. Words hidden inside paths, e-mail addresses or UTF-16 strings in an
   exe are caught as well.
2) User folder paths: `C:\\Users\\<name>` or `/home/<name>` of the build machine embedded in a file are reported.
   The shared GitHub Actions runner accounts (runneradmin and similar) are allowed.

To ban a new word: add its length and python -c "import hashlib;print(hashlib.sha256(b'word').hexdigest())" to BANNED.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

# (length, sha256(lowercase word))
BANNED = frozenset({
    (10, "1b9846779db4ca80e15dab8153dc9f0eb53f84f9f1c67f965f28fa7bd601f5cf"),
    (6, "7ee8118150e0ce023742beba6f10bf23aabbf0bc2c182f36fd1a6753cd21b4c6"),
    (7, "c1eb8e913000a8eb4e47226e1d8a9626a57c662197d9c051e6cf255d9c0c944f"),
    (7, "a5893a42b82043e945e25fba3ebd7d7d8b803b4bd946a1b8c461f62d6dc808d2"),
})
# User folders of the build machine. Shared runner accounts and placeholder names are allowed.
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
