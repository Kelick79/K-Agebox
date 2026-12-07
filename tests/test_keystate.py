"""keystate.classify: 자판 언어 ID + IME 모드 → 경고할 입력 언어."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["AGEBOX_LANG"] = "en"

import i18n  # noqa: E402
import keystate  # noqa: E402


class Classify(unittest.TestCase):
    def test_ime_languages_warn_only_in_native_mode(self):
        self.assertEqual(keystate.classify(0x0412, True), "ko")
        self.assertIsNone(keystate.classify(0x0412, False))
        self.assertEqual(keystate.classify(0x0411, True), "ja")
        self.assertIsNone(keystate.classify(0x0411, False))
        self.assertEqual(keystate.classify(0x0804, True), "zh-Hans")
        self.assertEqual(keystate.classify(0x0404, True), "zh-Hant")
        self.assertIsNone(keystate.classify(0x0804, None))

    def test_non_latin_layouts_always_warn(self):
        self.assertEqual(keystate.classify(0x0419, None), "ru")
        self.assertEqual(keystate.classify(0x0408, None), "el-GR")
        self.assertEqual(keystate.classify(0x040D, None), "he-IL")

    def test_latin_layouts_do_not_warn(self):
        for langid in (0x0409, 0x0809, 0x0407, 0x040C, 0x0C0A, 0x0416, 0x0816):
            self.assertIsNone(keystate.classify(langid, None), hex(langid))
        self.assertIsNone(keystate.classify(None, None))

    def test_korean_name(self):
        i18n.set_language("ko")
        self.assertEqual(keystate.language_name("ko"), "한글")
        i18n.set_language("en")
        self.assertEqual(keystate.language_name("ko"), "한국어")
        self.assertEqual(keystate.language_name("el-GR"), "el-GR")

    def test_reads_state_without_error(self):
        keystate.caps_lock_on()
        keystate.input_mode(None)


if __name__ == "__main__":
    unittest.main()
