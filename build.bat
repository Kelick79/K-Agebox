@echo off
chcp 65001 >nul
REM agebox Windows build. Needs Python 3.12 or later (python.org installer recommended).
cd /d "%~dp0"
if not exist .venv (py -3 -m venv .venv || python -m venv .venv)
call .venv\Scripts\activate.bat
python -m pip install --require-hashes --no-deps -r requirements-lock.txt || goto :err
REM Download the official age release, check its SHA-256 and put it in bin\ (skipped when already there).
python fetch_age.py || goto :noage
set ADD=--add-binary "bin\age.exe;bin" --add-binary "bin\age-plugin-batchpass.exe;bin"
if not exist assets\agebox.ico python make_icon.py || goto :err
python make_version.py || goto :err
pyinstaller --noconfirm --onefile --windowed --name agebox --icon assets\agebox.ico --version-file version_info.txt --add-data "assets;assets" --collect-all tkinterdnd2 --collect-all customtkinter %ADD% gui.py || goto :err
pyinstaller --noconfirm --onefile --console --name agebox-cli --icon assets\agebox.ico --version-file version_info.txt %ADD% cli.py || goto :err
for /f %%v in ('python -c "from version import __version__;print(__version__)"') do set VER=%%v
if exist dist\agebox-intro-v*.html del /q dist\agebox-intro-v*.html
python make_intro.py dist || goto :err
python make_notices.py dist || goto :err
REM Check whether personal words or this PC's user folder path ended up in the exe. Public releases come only from GitHub Actions.
python privacy_scan.py --unpack-exe dist || echo [WARNING] The files above contain information about this PC. Keep this build for personal use and do not publish it.
set REL=releases\v%VER%
if not exist %REL% mkdir %REL%
copy /y dist\agebox.exe %REL%\ >nul || goto :err
copy /y dist\agebox-cli.exe %REL%\ >nul || goto :err
copy /y dist\agebox-intro-v%VER%.html %REL%\ >nul || goto :err
copy /y dist\THIRD_PARTY_LICENSES.txt %REL%\ >nul
copy /y CHANGELOG.md %REL%\ >nul
copy /y README.md %REL%\ >nul
copy /y LICENSE %REL%\ >nul
copy /y THIRD_PARTY_NOTICES.md %REL%\ >nul
echo.
echo Done v%VER%: dist\agebox.exe (GUI), dist\agebox-cli.exe (command line), dist\agebox-intro-v%VER%.html
echo Release folder: %REL%\
pause
exit /b 0
:noage
echo Could not download age, or its SHA-256 did not match. Check the internet connection or see "age binaries" in README.
pause
exit /b 1
:err
echo Build failed. See the error above.
pause
exit /b 1
