# agebox: 파일 목록까지 숨기는 암호 잠금 도구 (Windows)

만든 사람: **Kelick - Directed by Human** · 라이선스: [MIT](LICENSE) · 서드파티 고지: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

> **English summary.** agebox is a small Windows tool that seals files and folders into one password-protected file with a random name. It streams `tar` → `zstd` → the official [age](https://github.com/FiloSottile/age) (scrypt passphrase mode), so file names, folder structure and sizes stay hidden and memory use stays flat (~300 MB) even for very large inputs. It does not implement any cryptography itself. The UI is available in 10 languages. Files can always be opened without agebox using `age`, `zstd` and `tar` (see "이 도구 없이 푸는 법" below).

파일·폴더를 **tar로 묶고 → zstd로 빠르게 압축 → 공식 age로 통째 암호화**합니다. 세 단계가 파이프로 이어져 흘러가므로(스트리밍) **파일이 몇십 GB여도 메모리는 약 300MB로 일정**합니다.
결과물은 `k3v9q2xw7m.age`처럼 **무작위 이름**의 파일 하나입니다. 암호 없이는 내용은 물론 **원래 파일·폴더 이름, 폴더 구조, 개별 파일 크기도 볼 수 없습니다**. 원래 이름은 암호화된 안쪽에만 있고, 풀 때 그대로 복원됩니다.
암호화는 직접 만들지 않았습니다. 공식 age(v1.3.1)를 그대로 호출하고, 표준 age 형식(scrypt 암호 모드)으로 저장합니다.

## 받기

[Releases](../../releases)에서 `agebox.exe`(GUI)와 `agebox-cli.exe`(명령줄)를 받습니다. 릴리스 파일은 GitHub Actions(`.github/workflows/release.yml`, Windows 러너)가 이 저장소의 소스로 빌드합니다. 설치 없이 exe 하나로 동작합니다.

## 쓰는 법

- **잠그기**: 파일이나 폴더를 `agebox.exe` 창(또는 아이콘) 위에 끌어다 놓고 암호를 두 번 입력합니다. 원본 옆에 무작위 이름의 `.age` 파일이 생기고, 원본은 그대로 남습니다(필요하면 직접 지우세요). 여러 개를 한 번에 놓으면 한 파일로 묶입니다.
- **풀기**: `.age` 파일을 끌어다 놓고 암호를 입력합니다. 같은 위치에 **원래 이름으로** 복원됩니다. 같은 이름이 이미 있으면 `(1)`을 붙여 덮어쓰지 않습니다.
- 암호가 틀리거나 파일이 손상·변조되면 거부되고, 아무 파일도 남지 않습니다(끝까지 인증이 통과해야만 결과를 옮깁니다).
- 명령줄: `agebox-cli c 폴더`, `agebox-cli x k3v9q2xw7m.age`, `agebox-cli l k3v9q2xw7m.age`(안에 든 원래 이름 목록 보기).

## 화면 언어 (v1.1.0부터)

English, 한국어, 日本語, 简体中文, 繁體中文, Español, Deutsch, Français, Português (Brasil), Русский 10개를 지원합니다.

- 처음에는 Windows 표시 언어를 따르고, 지원하지 않거나 알아내지 못하면 **영어**로 띄웁니다.
- 창 오른쪽 위 목록에서 고르면 바로 바뀌고 `%APPDATA%\agebox\settings.json`에 저장됩니다. "자동"을 고르면 다시 Windows 언어를 따릅니다.
- 환경변수 `AGEBOX_LANG`(예: `ko`, `ja`, `zh-Hant`, `auto`)이 가장 우선합니다. 명령줄 메시지도 같은 규칙을 따릅니다.
- 번역 고치기: `locales\<언어>.py`의 `STRINGS`만 고치면 됩니다. `{name}` 같은 중괄호 자리는 그대로 두세요. 빠진 문장은 영어로 보입니다. 새 언어는 파일을 만들고 `locales\__init__.py`와 `i18n.py`의 `LANGUAGES`에 한 줄씩 넣습니다.
- 아랍어·히브리어 같은 오른쪽→왼쪽 언어는 Tkinter가 배치를 제대로 지원하지 않아 넣지 않았습니다.

### 한글 같은 비영어 암호 (NFC 정규화)

같은 글자도 입력기나 OS에 따라 내부 바이트가 다를 수 있습니다(예: 완성형 `한` 한 글자 vs 자모 `ㅎ+ㅏ+ㄴ` 조합, 유니코드 NFC/NFD). 그러면 맞는 암호를 넣어도 풀리지 않을 수 있어서, v1.1.0부터는 **암호를 NFC로 정규화한 뒤 age에 넘깁니다**(잠글 때와 풀 때 모두, GUI와 명령줄 모두).

- **ASCII 암호는 전혀 바뀌지 않습니다.** Windows 한글 입력기는 원래 NFC로 입력하므로 v1.0.0에서 만든 한글 암호 파일도 대부분 그대로 열립니다.
- 예전 파일이 정규화 전 바이트로 잠겼다면, 정규화한 암호가 틀렸을 때 **입력 그대로의 암호로 한 번 더 시도**해서 엽니다(이때만 암호 확인이 한 번 더 걸려 약 0.5~1초 늘어남).
- 다른 age 도구로 풀 때는 그 도구가 암호를 정규화하지 않는다는 점을 기억하세요. 걱정되면 영문·숫자·기호로 된 긴 암호가 가장 안전합니다.

### 암호 입력 실수 막기 (v1.1.1부터)

- 암호 창에 **Caps Lock 켜짐**, **영어 아닌 입력 모드**(예: 한글 모드, 일본어 히라가나 모드, 러시아어 자판)를 황동색 표시로 보여 줍니다. 0.25초마다, 그리고 키를 누를 때마다 Windows에서 직접 읽습니다(`keystate.py`: `GetKeyState`, `GetKeyboardLayout`, `ImmGetConversionStatus`).
- 독일어·프랑스어처럼 라틴 문자 자판은 경고하지 않습니다. 한·중·일 입력기는 고유 문자 모드일 때만 경고합니다.
- 암호에 영어 외 글자가 있으면 다른 age 도구 호환에 대한 안내가 뜹니다.
- 잠글 때는 암호를 두 번 입력하고, 두 칸이 같은지 바로 표시합니다. 같아질 때까지 잠그기 버튼이 꺼져 있습니다.

## .exe 직접 만들기 (Windows)

1. python.org에서 Python 3.12 이상 설치 ("Add python.exe to PATH" 체크)
2. 이 폴더에서 `build.bat` 더블클릭. 처음 한 번 `fetch_age.py`가 공식 age 릴리스를 받아 SHA-256을 확인하고 `bin\`에 넣습니다.
3. `dist\agebox.exe`(GUI)와 `dist\agebox-cli.exe`(명령줄)가 생깁니다. age가 안에 들어 있어서 **이 .exe 하나만** 어디로 옮겨도 동작합니다.
4. 마지막에 `privacy_scan.py`가 exe에 이 PC의 사용자 폴더 경로 같은 정보가 들어갔는지 알려 줍니다. 직접 만든 exe를 남에게 나눠 줄 생각이면 이 경고를 확인하세요.

화면은 CustomTkinter로 만들었고 Windows 밝은/어두운 설정을 따라갑니다(`AGEBOX_THEME=light|dark`로 강제할 수 있습니다). 아이콘은 `make_icon.py`가 `assets\agebox.ico`로 그립니다. 2026-12-03 Windows 11 + Python 3.14에서 빌드와 잠그기·풀기·틀린 암호 거부를 확인했습니다.

팁: `agebox.exe` 바로가기를 `shell:sendto` 폴더에 넣으면 탐색기 우클릭 → 보내기 → agebox 로 쓸 수 있습니다.

### age 바이너리

이 저장소에는 실행 파일을 넣지 않습니다. `fetch_age.py`가 [공식 age v1.3.1 릴리스](https://github.com/FiloSottile/age/releases/tag/v1.3.1)의 `age-v1.3.1-windows-amd64.zip`을 받아, 아래 SHA-256이 맞을 때만 `bin\`에 `age.exe`, `age-plugin-batchpass.exe`, `LICENSE-age`를 둡니다. 하나라도 다르면 아무것도 쓰지 않고 멈춥니다.
- zip SHA-256 `c56e8ce22f7e80cb85ad946cc82d198767b056366201d3e1a2b93d865be38154`
- age.exe SHA-256 `90f5cc37249c06e0b302e476a8a63bcefeecd9437c192b8af33e6ff2d69558dd`
- age-plugin-batchpass.exe SHA-256 `2ccb4b7834903202e91f3deec08bfd82e86827ad22e11815f0fbfdf9df61cd50`

직접 빌드한 age를 쓰고 싶으면 Go 설치 후 `set GOBIN=%CD%\bin` → `go install filippo.io/age/cmd/age@v1.3.1 filippo.io/age/cmd/age-plugin-batchpass@v1.3.1` 로 `bin\`에 넣으세요(이때는 `fetch_age.py`가 해시가 다르다며 다시 받으려 하므로 `build.bat` 대신 PyInstaller 명령을 직접 실행합니다).

## 테스트

`python fetch_age.py` 후 `python -m unittest discover -s tests -v` (bin\의 age.exe를 씁니다). 푸시와 풀 리퀘스트마다, 그리고 릴리스 빌드 전에 GitHub Actions가 Windows에서 이 테스트를 돌립니다.

`tests/test_no_real_name.py`는 저장소의 모든 파일(이미지 포함)에 개인 식별 정보가 들어가지 않았는지 `privacy_scan.py`로 검사합니다. 막을 낱말은 해시로만 저장되어 있습니다. 릴리스 빌드는 같은 검사로 exe, 소개 HTML, 릴리스 노트까지 확인하고, 걸리면 릴리스를 올리지 않습니다.

## 이 도구 없이 푸는 법 (락인 방지)

공식 age 1.x와 zstd, tar만 있으면 됩니다. age 1.1.1로도 풀리는 것을 확인했습니다.

```
age -d -o 파일.tar.zst k3v9q2xw7m.age      (암호 입력)
zstd -d 파일.tar.zst
tar xf 파일.tar
```

## 속도 (4코어 리눅스 서버에서 측정, Windows PC에서는 다를 수 있음)

| 데이터 | 잠금 | 풀기 | 메모리(최대) |
|---|---|---|---|
| 압축 안 되는 1GB | 4.5초 | 3.6초 | 약 290MB |
| 압축 잘 되는 1GB | 1.6초 | 2.0초 | 약 300MB |
| 압축 안 되는 3GB | 13.9초 | 10.8초 | 약 290MB |

## 알아둘 점

- **작업마다 고정 약 0.5~1초**: age가 암호를 키로 바꿀 때 일부러 느린 scrypt를 씁니다. 무차별 대입을 어렵게 하는 장치입니다.
- **밖에서 보이는 것**: 전체 대략 크기, 파일 날짜, age 파일이라는 사실(첫 줄 `age-encryption.org/v1`)뿐입니다. 이름이 무작위라 본인도 구분이 어려우니 `agebox-cli l`이나 메모로 관리하세요. 파일 이름을 바꿔도 풀립니다.
- **암호 전달 방식**: 암호는 age 프로세스에 환경변수(`AGE_PASSPHRASE`)로 넘깁니다. 디스크에는 남지 않지만, 같은 Windows 계정으로 돌아가는 다른 프로그램은 작업 중 이 값을 읽을 수 있습니다. 그런 프로그램이 있다면 키 입력도 가로챌 수 있으므로 개인 PC 용도에서는 같은 수준의 위험으로 봤습니다.
- **암호 분실 = 복구 불가**. 단어 4개 이상 조합 같은 긴 암호를 권장합니다.

## 라이선스

agebox는 [MIT 라이선스](LICENSE)입니다. Copyright (c) 2026 Kelick - Directed by Human.
함께 들어가는 age(BSD-3-Clause), python-zstandard, CustomTkinter, tkinterdnd2, Pillow, Python, Tcl/Tk, PyInstaller 부트로더 등의 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있고, 릴리스마다 라이선스 원문 모음(`THIRD_PARTY_LICENSES.txt`)을 함께 올립니다.

이 소프트웨어는 있는 그대로 제공되며 어떤 보증도 하지 않습니다. 암호를 잊으면 누구도 파일을 복구할 수 없습니다.
