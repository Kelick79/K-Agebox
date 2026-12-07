"""언어 표와 암호 정규화 테스트. 실행: python -m unittest discover tests
age와 age-plugin-batchpass가 bin/ 또는 AGEBOX_AGE_DIR에 있어야 암호 관련 테스트가 돕니다."""
import os
import string
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["AGEBOX_LANG"] = "en"

import core  # noqa: E402
import i18n  # noqa: E402
from locales import TABLES  # noqa: E402

KO = "비밀번호한글암호"
KO_NFD = unicodedata.normalize("NFD", KO)


def fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


class Locales(unittest.TestCase):
    def test_every_language_has_every_key_and_same_placeholders(self):
        en = TABLES["en"]
        self.assertEqual(set(TABLES), set(i18n.LANGUAGES))
        for code, table in TABLES.items():
            self.assertEqual(set(table), set(en), code)
            for k, v in table.items():
                self.assertEqual(fields(v), fields(en[k]), (code, k))

    def test_match(self):
        cases = {"ko_KR": "ko", "ko-KR.UTF-8": "ko", "ja_JP": "ja", "zh_CN": "zh-Hans", "zh_SG": "zh-Hans",
                 "zh_TW": "zh-Hant", "zh-HK": "zh-Hant", "zh-Hant-MO": "zh-Hant", "zh-Hans": "zh-Hans",
                 "pt_PT": "pt-BR", "pt_BR": "pt-BR", "de_AT": "de", "fr_CA": "fr", "es_MX": "es",
                 "ru_RU": "ru", "en_GB": "en", "ar_SA": None, "he_IL": None, "C": None, "": None, None: None}
        for tag, want in cases.items():
            self.assertEqual(i18n.match(tag), want, tag)

    def test_fallback_to_english_for_missing_key(self):
        i18n.set_language("ko")
        try:
            TABLES["ko"].pop("btn_ok")
            self.assertEqual(i18n.t("btn_ok"), TABLES["en"]["btn_ok"])
        finally:
            TABLES["ko"]["btn_ok"] = "확인"
            i18n.set_language("en")

    def test_settings_roundtrip_and_env_override(self):
        with tempfile.TemporaryDirectory() as d:
            old = {k: os.environ.get(k) for k in ("APPDATA", "XDG_CONFIG_HOME", "AGEBOX_LANG")}
            os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = d
            os.environ.pop("AGEBOX_LANG")
            try:
                self.assertEqual(i18n.saved_choice(), "auto")
                i18n.save_choice("ja")
                self.assertEqual(i18n.saved_choice(), "ja")
                self.assertEqual(i18n.resolve(), "ja")
                os.environ["AGEBOX_LANG"] = "zh_TW"
                self.assertEqual(i18n.resolve(), "zh-Hant")
            finally:
                for k, v in old.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v


try:
    core.find_age()
    HAVE_AGE = True
except core.AgeNotFound:
    HAVE_AGE = False


@unittest.skipUnless(HAVE_AGE, "age not found")
class Passwords(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.src = self.d / "원본 폴더"
        self.src.mkdir()
        (self.src / "메모.txt").write_text("hello", encoding="utf-8")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.d, ignore_errors=True)

    def lock(self, pw):
        out = self.d / "a.age"
        core.encrypt_paths([self.src], out, pw)
        return out

    def unlock(self, archive, pw):
        dest = self.d / f"out{len(list(self.d.iterdir()))}"
        got = core.decrypt_to(archive, dest, pw)
        self.assertEqual((got[0] / "메모.txt").read_text(encoding="utf-8"), "hello")

    def raw_age_encrypt(self, pw):
        """정규화 없이 age에 그대로 넘겨 만든 파일 (v1.0.0이 만들던 것과 같음)."""
        out = self.d / "raw.age"
        # v1.0.0과 같은 경로: 정규화 없이 core 내부 _run_age로 직접 암호화
        import io, tarfile, zstandard as zstd
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            tf.add(self.src, arcname=self.src.name)
        data = zstd.ZstdCompressor(level=1).compress(buf.getvalue())
        p = core._run_age(["-e", "-j", "batchpass", "-o", str(out)], pw, stdin=subprocess.PIPE)
        p.communicate(data)
        self.assertEqual(p.returncode, 0)
        return out

    def test_nfd_and_nfc_inputs_are_the_same_password(self):
        a = self.lock(KO_NFD)
        self.unlock(a, KO)
        self.unlock(a, KO_NFD)
        b = self.lock(KO)
        self.unlock(b, KO_NFD)

    def test_ascii_password_unchanged_and_compatible_with_old_files(self):
        self.assertEqual(core.normalize_password("Correct horse 123!"), "Correct horse 123!")
        old = self.raw_age_encrypt("Correct horse 123!")
        self.unlock(old, "Correct horse 123!")

    def test_old_file_made_with_raw_nfd_password_still_opens(self):
        old = self.raw_age_encrypt(KO_NFD)
        self.unlock(old, KO_NFD)  # 정규화본이 틀리면 입력 그대로 한 번 더 시도

    def test_old_file_made_with_raw_nfc_password_opens_with_nfd_input(self):
        old = self.raw_age_encrypt(KO)
        self.unlock(old, KO_NFD)

    def test_wrong_password_still_rejected_and_leaves_nothing(self):
        a = self.lock(KO)
        dest = self.d / "nope"
        with self.assertRaises(core.WrongPassword) as cm:
            core.decrypt_to(a, dest, KO_NFD + "x")
        self.assertTrue(cm.exception.bad_passphrase)
        self.assertFalse(dest.exists())
        self.assertEqual(str(cm.exception), TABLES["en"]["err_wrong_password"])

    def test_list_names_uses_normalization(self):
        a = self.lock(KO)
        self.assertIn("원본 폴더/", core.list_names(a, KO_NFD))


if __name__ == "__main__":
    unittest.main()
