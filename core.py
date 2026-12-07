"""agebox 핵심 모듈: tar로 묶고 → zstd로 빠르게 압축 → 공식 age로 통째 암호화 (전부 스트리밍).

결과 파일(무작위이름.age, 예: k3v9q2xw7m.age)은 표준 age 형식(scrypt 암호 모드)입니다.
이 도구가 없어도 공식 age CLI로 풀 수 있습니다:
    age -d -o 파일.tar.zst 무작위이름.age   (암호 입력)
    zstd -d 파일.tar.zst && tar xf 파일.tar

원래 파일 이름·폴더 구조·크기는 tar 안에 있고(잠금 파일 이름은 무작위) tar 전체가 암호화되므로,
암호 없이는 목록을 볼 수 없습니다.

암호화는 직접 구현하지 않습니다. 공식 age 실행파일(v1.3+)과 age-plugin-batchpass를 하위 프로세스로 호출하고,
데이터는 파이프로 흘려보내므로 파일 크기와 상관없이 메모리 사용량이 일정합니다.

암호는 age에 넘기기 전에 유니코드 NFC로 정규화합니다(한글처럼 같은 글자가 여러 바이트열로 입력될 수 있는 경우 대비).
ASCII 암호는 바뀌지 않습니다. 풀 때 정규화한 암호가 틀리면 입력 그대로의 암호로 한 번 더 시도합니다(예전 파일 호환).
"""
from __future__ import annotations

import os
import secrets
import shutil
import string
import tarfile
from pathlib import Path
from typing import Callable, Iterable, Optional

import subprocess
import sys
import tempfile
import unicodedata

import zstandard as zstd

from i18n import t

__all__ = ["encrypt_paths", "decrypt_to", "list_names", "WrongPassword", "unique_path", "SUFFIX",
           "default_archive_name", "total_size", "find_age", "AgeNotFound", "normalize_password"]

SUFFIX = ".age"
ZSTD_LEVEL = 1  # 속도 우선. 압축률이 더 필요하면 3~6.


class WrongPassword(Exception):
    """암호가 틀렸거나 파일이 손상되었거나 age 파일이 아님."""

    def __init__(self, msg: str, bad_passphrase: bool = False):
        super().__init__(msg)
        self.bad_passphrase = bad_passphrase  # True: 파일은 정상이고 암호만 틀림


def normalize_password(password: str) -> str:
    """age에 넘길 암호. NFC 정규화(ASCII는 그대로)."""
    return unicodedata.normalize("NFC", password)


def _password_candidates(password: str) -> list[str]:
    """풀 때 시도할 암호 순서: NFC 정규화본, 그리고 그것과 다르면 입력 그대로."""
    n = normalize_password(password)
    return [n] if n == password else [n, password]


class AgeNotFound(Exception):
    """age 실행파일 또는 age-plugin-batchpass를 찾지 못함."""


_EXE = ".exe" if os.name == "nt" else ""
_CHUNK = 1 << 20  # 1MB 단위로 흘려보냄


def _search_dirs() -> list[Path]:
    dirs = []
    if os.environ.get("AGEBOX_AGE_DIR"):
        dirs.append(Path(os.environ["AGEBOX_AGE_DIR"]))
    if getattr(sys, "frozen", False):  # PyInstaller로 묶인 경우: 실행파일 안에 동봉된 bin
        dirs.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "bin")
        dirs.append(Path(sys.executable).parent)
    dirs.append(Path(__file__).resolve().parent / "bin")
    return dirs


def find_age() -> tuple[str, dict]:
    """age 실행 경로와, 플러그인을 찾을 수 있도록 PATH를 고친 환경변수를 돌려줍니다."""
    import shutil as _sh
    for d in _search_dirs():
        age = d / f"age{_EXE}"
        if age.is_file() and (d / f"age-plugin-batchpass{_EXE}").is_file():
            env = os.environ.copy()
            env["PATH"] = str(d) + os.pathsep + env.get("PATH", "")
            return str(age), env
    age = _sh.which("age")
    if age and _sh.which("age-plugin-batchpass"):
        return age, os.environ.copy()
    raise AgeNotFound(t("err_age_not_found"))


def _run_age(args: list[str], password: str, **kw) -> subprocess.Popen:
    age, env = find_age()
    env["AGE_PASSPHRASE"] = password
    env.pop("AGE_PASSPHRASE_FD", None)
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0  # 검은 콘솔 창 안 뜨게
    return subprocess.Popen([age, *args], env=env, creationflags=flags, **kw)


def _age_error(stderr_file) -> str:
    stderr_file.seek(0)
    return stderr_file.read().decode("utf-8", "replace").strip()


def unique_path(p: Path) -> Path:
    """이미 있으면 'name (1).ext' 식으로 피해 갑니다."""
    if not p.exists():
        return p
    stem, suf = (p.stem, p.suffix) if p.is_file() or p.suffix == SUFFIX else (p.name, "")
    i = 1
    while True:
        cand = p.with_name(f"{stem} ({i}){suf}")
        if not cand.exists():
            return cand
        i += 1


_ALPHABET = string.ascii_lowercase + string.digits


def random_name() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(10)) + SUFFIX


def default_archive_name(sources: list[Path]) -> Path:
    """원본 옆에 무작위 이름(예: k3v9q2xw7m.age)으로 만듭니다. 원래 이름은 암호화된 내부에만 남습니다."""
    folder = sources[0].parent
    while True:
        cand = folder / random_name()
        if not cand.exists():
            return cand


def total_size(paths: Iterable[str | os.PathLike]) -> int:
    n = 0
    for p in map(Path, paths):
        if p.is_file():
            n += p.stat().st_size
        elif p.is_dir():
            for root, _dirs, files in os.walk(p):
                for f in files:
                    try:
                        n += (Path(root) / f).stat().st_size
                    except OSError:
                        pass
    return n


def encrypt_paths(
    sources: Iterable[str | os.PathLike],
    archive: str | os.PathLike,
    password: str,
    log: Optional[Callable[[str], None]] = None,
) -> Path:
    if not password:
        raise ValueError(t("err_empty_password"))
    password = normalize_password(password)
    srcs = [Path(s).resolve() for s in sources]
    for s in srcs:
        if not s.exists():
            raise FileNotFoundError(s)
    archive = Path(archive)
    tmp = archive.with_name(archive.name + ".part")
    with tempfile.TemporaryFile() as err:
        proc = _run_age(["-e", "-j", "batchpass", "-o", str(tmp)], password,
                        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
        try:
            cctx = zstd.ZstdCompressor(level=ZSTD_LEVEL, threads=-1)
            with cctx.stream_writer(proc.stdin, closefd=False, write_size=_CHUNK) as zw:
                with tarfile.open(fileobj=zw, mode="w|", format=tarfile.PAX_FORMAT,
                                  bufsize=_CHUNK, copybufsize=_CHUNK) as tar:
                    for s in srcs:
                        if log:
                            log(t("log_locking", name=s.name))
                        tar.add(s, arcname=s.name)
            proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(t("err_encrypt", detail=_age_error(err)))
            os.replace(tmp, archive)
        except BaseException as e:
            proc.kill()
            proc.wait()
            tmp.unlink(missing_ok=True)
            if isinstance(e, BrokenPipeError):
                raise RuntimeError(t("err_encrypt", detail=_age_error(err))) from e
            raise
    return archive


class _AgeReader:
    """age -d 의 출력을 스트림으로 읽고, 끝나면 종료 코드로 성공/실패를 판정합니다."""

    def __init__(self, archive, password: str):
        self.err = tempfile.TemporaryFile()
        self.proc = _run_age(["-d", "-j", "batchpass", str(archive)], password,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self.err)

    def check(self):
        self.proc.stdout.close()
        rc = self.proc.wait()
        if rc != 0:
            msg = _age_error(self.err)
            if "incorrect passphrase" in msg or "no identity matched" in msg:
                raise WrongPassword(t("err_wrong_password"), bad_passphrase=True)
            raise WrongPassword(t("err_corrupt", detail=msg.splitlines()[0] if msg else rc))

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        self.err.close()


def _with_candidates(fn, password: str):
    """정규화한 암호로 먼저 시도하고, '암호가 틀림'일 때만 입력 그대로의 암호로 다시 시도합니다."""
    cands = _password_candidates(password)
    for i, pw in enumerate(cands):
        try:
            return fn(pw)
        except WrongPassword as e:
            if not e.bad_passphrase or i == len(cands) - 1:
                raise


def list_names(archive, password: str) -> list[str]:
    return _with_candidates(lambda pw: _list_names_once(archive, pw), password)


def _list_names_once(archive, password: str) -> list[str]:
    r = _AgeReader(archive, password)
    try:
        try:
            zr = zstd.ZstdDecompressor().stream_reader(r.proc.stdout, read_size=_CHUNK)
            with tarfile.open(fileobj=zr, mode="r|", bufsize=_CHUNK, copybufsize=_CHUNK) as tar:
                names = [m.name + ("/" if m.isdir() else "") for m in tar]
        except (tarfile.TarError, zstd.ZstdError, EOFError):
            r.check()
            raise
        r.check()
        return names
    finally:
        r.close()


def decrypt_to(archive, dest_dir=None, password: str = "",
               log: Optional[Callable[[str], None]] = None) -> list[Path]:
    """원래 이름 그대로 dest_dir(기본: 잠금 파일이 있는 폴더)에 복원합니다.
    같은 이름이 이미 있으면 덮어쓰지 않고 'name (1)'로 둡니다. 복원된 최상위 경로 목록을 돌려줍니다.
    암호가 틀리거나 파일이 변조되면 임시 폴더를 지우고 아무것도 남기지 않습니다."""
    archive = Path(archive)
    if not archive.is_file():
        raise FileNotFoundError(archive)
    dest = Path(dest_dir) if dest_dir else archive.resolve().parent
    created = not dest.exists()
    dest.mkdir(parents=True, exist_ok=True)
    try:
        return _with_candidates(lambda pw: _decrypt_once(archive, dest, pw, log), password)
    except BaseException:
        if created:
            try:
                dest.rmdir()  # 실패했으면 새로 만든 빈 폴더도 남기지 않음
            except OSError:
                pass
        raise


def _decrypt_once(archive: Path, dest: Path, password: str, log) -> list[Path]:
    tmp = dest / f".agebox-{secrets.token_hex(4)}.tmp"
    tmp.mkdir()
    restored: list[Path] = []
    r = _AgeReader(archive, password)
    try:
        if log:
            log(t("log_unlocking"))
        try:
            zr = zstd.ZstdDecompressor().stream_reader(r.proc.stdout, read_size=_CHUNK)
            with tarfile.open(fileobj=zr, mode="r|", bufsize=_CHUNK, copybufsize=_CHUNK) as tar:
                # filter="data": 절대경로, ../, 위험한 링크·권한을 차단 (Python 3.12+)
                tar.extractall(tmp, filter="data")
        except (tarfile.TarError, zstd.ZstdError, EOFError, OSError):
            r.check()  # age 쪽 실패(틀린 암호/변조)면 그 이유로 예외
            raise
        r.check()  # 끝까지 인증이 통과해야만 결과를 옮김
        for item in sorted(tmp.iterdir()):
            target = unique_path(dest / item.name)
            os.replace(item, target)
            restored.append(target)
    finally:
        r.close()
        shutil.rmtree(tmp, ignore_errors=True)
    return restored
