@echo off
chcp 65001 >nul
REM agebox Windows 빌드. Python 3.12 이상 필요 (python.org 설치본 권장).
cd /d "%~dp0"
if not exist .venv (py -3 -m venv .venv || python -m venv .venv)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || goto :err
REM 공식 age 릴리스를 받아 SHA-256을 확인하고 bin\에 넣습니다(이미 있으면 건너뜀).
python fetch_age.py || goto :noage
set ADD=--add-binary "bin\age.exe;bin" --add-binary "bin\age-plugin-batchpass.exe;bin"
if not exist assets\agebox.ico python make_icon.py || goto :err
python make_version.py || goto :err
pyinstaller --noconfirm --onefile --windowed --name agebox --icon assets\agebox.ico --version-file version_info.txt --add-data "assets;assets" --collect-all tkinterdnd2 --collect-all customtkinter %ADD% gui.py || goto :err
pyinstaller --noconfirm --onefile --console --name agebox-cli --icon assets\agebox.ico --version-file version_info.txt %ADD% cli.py || goto :err
REM 릴리스마다 앱 소개 HTML을 새로 만들어 exe 옆과 releases\v버전 폴더에 함께 넣습니다.
for /f %%v in ('python -c "from version import __version__;print(__version__)"') do set VER=%%v
if exist dist\agebox-소개-v*.html del /q dist\agebox-소개-v*.html
python make_intro.py dist || goto :err
python make_notices.py dist || goto :err
REM 개인 식별 낱말이나 이 PC의 사용자 폴더 경로가 exe에 들어갔는지 검사합니다. 공개 배포는 GitHub Actions 빌드만 씁니다.
python privacy_scan.py dist || echo [주의] 위 파일에 이 PC의 정보가 들어 있습니다. 이 빌드는 개인용으로만 쓰고 공개 배포하지 마세요.
set REL=releases\v%VER%
if not exist %REL% mkdir %REL%
copy /y dist\agebox.exe %REL%\ >nul || goto :err
copy /y dist\agebox-cli.exe %REL%\ >nul || goto :err
copy /y dist\agebox-소개-v%VER%.html %REL%\ >nul || goto :err
copy /y CHANGELOG.md %REL%\ >nul
copy /y README.md %REL%\ >nul
copy /y LICENSE %REL%\ >nul
copy /y THIRD_PARTY_NOTICES.md %REL%\ >nul
copy /y dist\THIRD_PARTY_LICENSES.txt %REL%\ >nul
echo.
echo 완료 v%VER%: dist\agebox.exe (GUI), dist\agebox-cli.exe (명령줄), dist\agebox-소개-v%VER%.html
echo 릴리스 묶음: %REL%\  (exe 둘, 소개 HTML, CHANGELOG, README, LICENSE, THIRD_PARTY_NOTICES)
pause
exit /b 0
:noage
echo age를 받지 못했거나 SHA-256이 맞지 않습니다. 인터넷 연결을 확인하거나 README의 "age 바이너리" 참고.
pause
exit /b 1
:err
echo 빌드 실패. 위 오류를 확인하세요.
pause
exit /b 1
