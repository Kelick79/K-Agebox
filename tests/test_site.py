"""The website (make_site.py) builds, stays static and passes the privacy scan."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import make_site  # noqa: E402
import privacy_scan  # noqa: E402


class Site(unittest.TestCase):
    def build(self, release):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = make_site.build(Path(tmp.name) / "site", release)
        return out, (out / "index.html").read_text(encoding="utf-8")

    def test_release_links(self):
        out, page = self.build("1.1.4")
        self.assertIn("/releases/download/v1.1.4/agebox.exe", page)
        self.assertIn("/releases/download/v1.1.4/SHA256SUMS.txt", page)
        self.assertIn("v1.1.4", page)

    def test_no_release_yet(self):
        _, page = self.build(None)
        self.assertNotIn("/releases/download/", page)
        self.assertIn(f"{make_site.REPO_URL}/releases", page)

    def test_static_and_complete(self):
        out, page = self.build("1.1.4")
        self.assertIn("Content-Security-Policy", page)
        self.assertNotIn("<script", page.lower())
        self.assertIsNone(re.search(r"\$[a-z_]+", page), "unfilled template placeholder")
        for ref in re.findall(r'(?:src|href)="([^"]+)"', page):
            if not re.match(r"https?://|#", ref):
                self.assertTrue((out / ref).is_file(), f"missing site file {ref}")
        for ref in re.findall(r'src="([^"]+)"', page):
            self.assertFalse(ref.startswith("http"), f"external resource {ref}")
        self.assertIn("Kelick - Directed by Human", page)
        self.assertIn(make_site.SPONSOR_URL, page)

    def test_unreleased_changes_hidden(self):
        _, page = self.build("1.1.3")
        self.assertIn("v1.1.3", page)
        self.assertNotIn("<h3>v1.1.4", page)

    def test_bad_release_rejected(self):
        with self.assertRaises(SystemExit):
            self.build("1.1.4; rm -rf /")

    def test_privacy(self):
        out, _ = self.build("1.1.4")
        self.assertEqual(privacy_scan.scan([out]), [])


if __name__ == "__main__":
    unittest.main()
