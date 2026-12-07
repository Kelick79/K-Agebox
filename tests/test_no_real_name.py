"""저장소의 모든 추적 파일(텍스트, 이미지, 아이콘 포함)에 개인 식별 정보가 없는지 지킨다.
만든 사람 표기와 식별자는 kelick으로 쓴다. 검사 규칙은 privacy_scan.py 한 곳에 있고, 릴리스 빌드도 같은 규칙으로 exe를 검사한다."""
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
        self.assertEqual(privacy_scan.scan(files), [], "개인 식별 정보로 보이는 내용이 있습니다. kelick으로 바꾸세요")

    def test_detector_catches_hidden_words(self):
        # 가짜 낱말로 검사기가 붙여 쓴 경로, 이메일, UTF-16 문자열 속 낱말을 잡는지 확인한다
        fake = {(6, hashlib.sha256(b"zqxwvu").hexdigest())}
        self.assertTrue(privacy_scan.banned_hit(b"C:\\_ZqxWvuWorks\\x", fake))
        self.assertTrue(privacy_scan.banned_hit(b"me@zqxwvu.example", fake))
        self.assertTrue(privacy_scan.banned_hit("ZQXWVU".encode("utf-16-le"), fake))
        self.assertFalse(privacy_scan.banned_hit(b"zqxwv u", fake))
        self.assertFalse(privacy_scan.banned_hit(b"Kelick - Directed by Human"))

    def test_detector_catches_user_folders(self):
        self.assertEqual(privacy_scan.user_paths(b"C:\\Users\\runneradmin\\AppData"), set())
        who = "some" + "body"  # 검사 문자열이 이 파일에 그대로 있으면 스스로 걸리므로 나눠 쓴다
        self.assertTrue(privacy_scan.user_paths(f"C:\\Users\\{who}\\src\\gui.py".encode()))
        self.assertTrue(privacy_scan.user_paths(f"C:\\Users\\{who}".encode("utf-16-le")))
        self.assertTrue(privacy_scan.user_paths(f"/home/{who}/agebox/core.py".encode()))


if __name__ == "__main__":
    unittest.main()
