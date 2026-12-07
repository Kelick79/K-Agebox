"""명령줄 사용법
  agebox c 파일또는폴더... [-o 결과.age]   잠그기 (기본: 원본 옆에 무작위이름.age)
  agebox x 무작위이름.age [-o 출력폴더]      풀기 (기본: 같은 폴더에 원래 이름으로 복원)
  agebox l 무작위이름.age                    목록 보기
암호는 실행 중에 입력받습니다(화면에 안 보임).
메시지 언어는 GUI에서 고른 언어(없으면 Windows 표시 언어, 그것도 아니면 영어)를 따르고, AGEBOX_LANG=ko 처럼 바꿀 수 있습니다.
"""
import argparse
import getpass
import os
import sys
import time
from pathlib import Path

from version import AUTHOR, __version__
from i18n import t
from core import WrongPassword, decrypt_to, default_archive_name, encrypt_paths, list_names


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agebox", description=t("cli_desc"))
    ap.add_argument("--version", action="version", version=f"agebox {__version__} · {AUTHOR}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("c", help=t("cli_help_c"))
    c.add_argument("sources", nargs="+")
    c.add_argument("-o", "--out")
    x = sub.add_parser("x", help=t("cli_help_x"))
    x.add_argument("archive")
    x.add_argument("-o", "--out")
    l = sub.add_parser("l", help=t("cli_help_l"))
    l.add_argument("archive")
    a = ap.parse_args(argv)

    # 자동화/테스트용: 환경변수 AGEBOX_PASSWORD (평소엔 쓰지 마세요)
    pw = os.environ.get("AGEBOX_PASSWORD")
    if pw is None:
        pw = getpass.getpass(t("cli_password"))
        if a.cmd == "c" and getpass.getpass(t("cli_password_confirm")) != pw:
            print(t("cli_mismatch"), file=sys.stderr)
            return 2
    t0 = time.perf_counter()
    try:
        if a.cmd == "c":
            srcs = [Path(s) for s in a.sources]
            out = Path(a.out) if a.out else default_archive_name([s.resolve() for s in srcs])
            encrypt_paths(srcs, out, pw, log=print)
            print(t("cli_done", path=out))
        elif a.cmd == "x":
            for p in decrypt_to(a.archive, a.out, pw, log=print):
                print(t("cli_restored", path=p))
        else:
            print("\n".join(list_names(a.archive, pw)))
    except WrongPassword as e:
        print(t("cli_error", msg=e), file=sys.stderr)
        return 1
    print(t("cli_seconds", sec=f"{time.perf_counter() - t0:.2f}"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
