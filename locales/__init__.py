"""언어별 문장 표. 언어 하나 = 파일 하나. 새 언어를 넣으려면 파일을 만들고 아래 두 곳과 i18n.LANGUAGES에 추가합니다.
PyInstaller가 모든 파일을 exe에 넣도록 일부러 하나씩 import 합니다."""
from . import de, en, es, fr, ja, ko, pt_BR, ru, zh_Hans, zh_Hant

TABLES = {
    "en": en.STRINGS,
    "ko": ko.STRINGS,
    "ja": ja.STRINGS,
    "zh-Hans": zh_Hans.STRINGS,
    "zh-Hant": zh_Hant.STRINGS,
    "es": es.STRINGS,
    "de": de.STRINGS,
    "fr": fr.STRINGS,
    "pt-BR": pt_BR.STRINGS,
    "ru": ru.STRINGS,
}
