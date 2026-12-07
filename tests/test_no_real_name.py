"""Keeps personally identifying information out of every tracked file (text, images and icons included).
Author credit and identifiers use "kelick". The rules live in privacy_scan.py; the release build applies them to the exe."""
import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import privacy_scan  # noqa: E402


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        files = [ROOT / p for p in out.splitlines()]
        if files:
            return [p for p in files if p.is_file()]
    except (OSError, subprocess.CalledProcessError):
        pass
    skip = {".git", ".venv", "build", "dist", "bin", "releases", "__pycache__"}
    return [p for p in ROOT.rglob("*") if p.is_file() and not skip & set(p.relative_to(ROOT).parts)]


class NoRealName(unittest.TestCase):
    def test_tracked_files(self):
        files = tracked_files()
        self.assertGreater(len(files), 10)
        self.assertEqual(privacy_scan.scan(files), [], "Found what looks like personal information. Replace it with kelick.")

    def test_detector_catches_hidden_words(self):
        # A made-up word checks that the detector finds words inside paths, e-mail addresses and UTF-16 strings
        fake = {(6, hashlib.sha256(b"zqxwvu").hexdigest())}
        self.assertTrue(privacy_scan.banned_hit(b"C:\\_ZqxWvuWorks\\x", fake))
        self.assertTrue(privacy_scan.banned_hit(b"me@zqxwvu.example", fake))
        self.assertTrue(privacy_scan.banned_hit("ZQXWVU".encode("utf-16-le"), fake))
        self.assertTrue(privacy_scan.banned_hit(b"Zqx Wvu", fake))
        self.assertTrue(privacy_scan.banned_hit(b"zqx.wvu@example.com", fake))
        self.assertFalse(privacy_scan.banned_hit(b"zqx, wvu", fake))
        self.assertFalse(privacy_scan.banned_hit(b"Kelick - Directed by Human"))

    def test_detector_catches_user_folders(self):
        self.assertEqual(privacy_scan.user_paths(b"C:\\Users\\runneradmin\\AppData"), set())
        who = "some" + "body"  # split so this file does not trip its own check
        self.assertTrue(privacy_scan.user_paths(f"C:\\Users\\{who}\\src\\gui.py".encode()))
        self.assertTrue(privacy_scan.user_paths(f"C:\\Users\\{who}".encode("utf-16-le")))
        self.assertTrue(privacy_scan.user_paths(f"/home/{who}/agebox/core.py".encode()))


if __name__ == "__main__":
    unittest.main()
