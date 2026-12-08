"""Checks files for personally identifying information. Used by the repository tests and by the release build
(exe, release notes) and by the website workflow (built site).

Usage: python privacy_scan.py [--unpack-exe] FILE_OR_FOLDER ...     (exit code 1 when something is found)
       --unpack-exe also scans every file packed inside PyInstaller exe files (needs PyInstaller installed),
       because the packed archive is compressed and a plain byte scan cannot see into it.

1) Banned words are stored only as SHA-256 hashes, so this public file does not reveal them.
   Each file is read as latin-1 and as UTF-16LE and split into lowercase alphanumeric runs, where single separators
   (space, dot, underscore, hyphen) are dropped so "first last", "first.last" and "first_last" read as "firstlast".
   Every substring of a banned word's length is hashed and compared. Words hidden inside paths, e-mail addresses or
   UTF-16 strings in an exe are caught as well. Only distinctive words are banned (a common first name alone would
   match unrelated people credited in third-party license texts).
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
    (7, "c1eb8e913000a8eb4e47226e1d8a9626a57c662197d9c051e6cf255d9c0c944f"),
    (7, "a5893a42b82043e945e25fba3ebd7d7d8b803b4bd946a1b8c461f62d6dc808d2"),
})
# User folders of the build machine. Shared runner accounts and placeholder names are allowed.
USER_PATH = re.compile(r"(?:[a-z]:[\\/]+users[\\/]+|/home/|/users/)([a-z0-9._-]{2,})", re.I)
ALLOWED_USERS = {"runneradmin", "runner", "public", "default", "default user", "all users", "user", "username",
                 "me", "you", "name", "example",
                 # example paths inside third-party code bundled in the exe (CPython docs, PyInstaller sources)
                 "barney", "brenainn"}


def _texts(data: bytes) -> tuple[str, str]:
    return data.decode("latin-1"), data.decode("utf-16-le", errors="ignore")


_RUN = re.compile(r"[a-z0-9]+(?:[ ._\-][a-z0-9]+)*")
_SEP = re.compile(r"[ ._\-]")


def _runs(text: str, min_len: int):
    for m in _RUN.finditer(text):
        run = _SEP.sub("", m.group(0))
        if len(run) >= min_len:
            yield run


def banned_hit(data: bytes, banned=BANNED) -> bool:
    lengths = sorted({n for n, _ in banned})
    hashes = {h for _, h in banned}
    for text in _texts(data):
        for run in _runs(text.lower(), lengths[0]):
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


def _check(label: str, data: bytes, check_user_paths: bool) -> list[str]:
    problems = []
    if banned_hit(data):
        problems.append(f"{label}: personal word")
    if check_user_paths:
        for hit in sorted(user_paths(data))[:5]:
            problems.append(f"{label}: user folder path {hit!r}")
    return problems


def pyinstaller_entries(exe: Path):
    """Yields (name, bytes) for every file packed in a PyInstaller exe, including modules inside the PYZ archive."""
    import tempfile
    from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader
    arch = CArchiveReader(str(exe))
    for name in arch.toc:
        data = arch.extract(name)
        if not isinstance(data, bytes):
            continue
        if name.lower().endswith(".pyz"):
            with tempfile.TemporaryDirectory() as tmp:
                pyz = Path(tmp) / "a.pyz"
                pyz.write_bytes(data)
                z = ZlibArchiveReader(str(pyz))
                for mod in z.toc:
                    try:
                        code = z.extract(mod, raw=True)
                    except TypeError:
                        code = z.extract(mod)
                    if isinstance(code, bytes):
                        yield f"{name}/{mod}", code
        else:
            yield name, data


def scan(paths: list[Path], check_user_paths: bool = True, unpack_exe: bool = False) -> list[str]:
    problems = []
    files = []
    for p in paths:
        files += [f for f in p.rglob("*") if f.is_file()] if p.is_dir() else [p]
    for f in files:
        problems += _check(str(f), f.read_bytes(), check_user_paths)
        if unpack_exe and f.suffix.lower() == ".exe":
            count = 0
            for name, data in pyinstaller_entries(f):
                count += 1
                problems += _check(f"{f}!{name}", data, check_user_paths)
            print(f"{f}: scanned {count} packed files")
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    unpack = "--unpack-exe" in argv
    args = [a for a in argv if a != "--unpack-exe"]
    problems = scan([Path(a) for a in args], unpack_exe=unpack)
    for line in problems:
        print(line, file=sys.stderr)
    print("privacy scan: " + ("FAILED" if problems else "OK") + f" ({len(args)} path(s))")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
