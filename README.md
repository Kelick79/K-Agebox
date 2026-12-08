# agebox: a password time capsule that hides file names too (Windows)

**Website: https://kelick79.github.io/K-Agebox/** · [Sponsor](https://github.com/sponsors/Kelick79)

By **Kelick - Directed by Human** · License: [MIT](LICENSE) · Third-party notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) · Security: [SECURITY.md](SECURITY.md)

agebox seals files and folders into one password-protected file. It **archives them with tar, compresses with zstd and encrypts the whole stream with the official [age](https://github.com/FiloSottile/age)**. The three steps run as one pipe, so memory use stays around **300 MB even for tens of gigabytes**.

The result is a single file with a **random name** such as `k3v9q2xw7m.age`. Without the password nobody can see the contents, **the original file and folder names, the folder structure or individual file sizes**. Original names exist only inside the encryption and come back when you open the file.

agebox does not implement any cryptography. It calls the official age (v1.3.1) and writes standard age files (scrypt passphrase mode).

## Download

Get `agebox.exe` (GUI) and `agebox-cli.exe` (command line) from the [website](https://kelick79.github.io/K-Agebox/#download) or [Releases](../../releases). Release files are built from this repository by GitHub Actions on a Windows runner (`.github/workflows/release.yml`), and each release lists their SHA-256 in `SHA256SUMS.txt`. No installation is needed.

## Usage

- **Seal**: drop files or folders on the `agebox.exe` window (or icon) and enter a password twice. A randomly named `.age` file appears next to the originals, which are left untouched (delete them yourself if needed). Dropping several items bundles them into one file.
- **Open**: drop a `.age` file and enter the password. Everything is restored in the same place under the **original names**. If a name already exists, `(1)` is added instead of overwriting.
- A wrong password or a damaged or tampered file is rejected and nothing is left behind. Results are moved into place only after authentication succeeds to the very end.
- Command line: `agebox-cli c folder`, `agebox-cli x k3v9q2xw7m.age`, `agebox-cli l k3v9q2xw7m.age` (list the original names inside).

Tip: put a shortcut to `agebox.exe` in the `shell:sendto` folder to use right-click, Send to, agebox in Explorer.

## Languages

English, 한국어, 日本語, 简体中文, 繁體中文, Español, Deutsch, Français, Português (Brasil) and Русский.

- agebox starts in the Windows display language, or in **English** when that language is not supported or cannot be detected.
- A language picked in the top-right list applies immediately and is saved in `%APPDATA%\agebox\settings.json`. "Auto" follows Windows again.
- The `AGEBOX_LANG` environment variable (e.g. `ko`, `ja`, `zh-Hant`, `auto`) takes priority. Command line messages follow the same rule.
- To fix a translation, edit `STRINGS` in `locales/<language>.py` and keep placeholders such as `{name}`. Missing strings fall back to English. To add a language, create a file and add one line each to `locales/__init__.py` and `LANGUAGES` in `i18n.py`.
- Right-to-left languages such as Arabic and Hebrew are not included because Tkinter cannot lay them out properly.

### Non-English passwords (NFC normalization)

The same characters can arrive as different bytes depending on the input method or OS (for example a precomposed Hangul syllable versus its separate jamo, Unicode NFC versus NFD). A correct password could then fail. agebox therefore **normalizes passwords to NFC before passing them to age**, both when sealing and opening, in the GUI and on the command line.

- **ASCII passwords are never changed.** The Windows Korean IME already types NFC, so most files sealed with v1.0.0 open as before.
- If an older file was sealed with unnormalized bytes and the normalized password fails, agebox **tries once more with the password exactly as typed** (this adds one more key derivation, about 0.5 to 1 s).
- Other age tools do not normalize passwords. If that worries you, a long password of letters, digits and symbols is the safest choice.

### Preventing password typos

- The password dialog shows a brass-colored notice when **Caps Lock is on** or when a **non-English input mode** is active (Korean Hangul mode, Japanese Hiragana mode, a Russian keyboard and so on). The state is read from Windows every 0.25 s and on every key press (`keystate.py`: `GetKeyState`, `GetKeyboardLayout`, `ImmGetConversionStatus`).
- Latin keyboards such as German or French do not trigger the notice. Chinese, Japanese and Korean IMEs trigger it only in their native-script mode.
- If the password contains non-English characters, a note explains the compatibility with other age tools.
- When sealing, the password is typed twice and the dialog shows live whether both fields match. The Seal button stays disabled until they do.

## Building the exe yourself (Windows)

1. Install Python 3.12 or later from python.org (check "Add python.exe to PATH").
2. Double-click `build.bat` in this folder. It installs hash-pinned packages from `requirements-lock.txt`, and on the first run `fetch_age.py` downloads the official age release, checks its SHA-256 and puts it in `bin\`.
3. `dist\agebox.exe` (GUI) and `dist\agebox-cli.exe` (command line) are created. age is bundled inside, so **the single exe** works wherever you move it.
4. At the end, `privacy_scan.py` reports whether information about your PC, such as your user folder path, ended up in the exe. Check this warning before sharing a build you made yourself.

The UI uses CustomTkinter and follows the Windows light/dark setting (`AGEBOX_THEME=light|dark` forces one). `make_icon.py` draws the icon into `assets\agebox.ico`, and `tools/make_screens.py` renders the screenshots in `docs/screens/` from the real GUI code on a virtual display.

### age binaries

This repository contains no executables. `fetch_age.py` downloads `age-v1.3.1-windows-amd64.zip` from the [official age v1.3.1 release](https://github.com/FiloSottile/age/releases/tag/v1.3.1) and writes `age.exe`, `age-plugin-batchpass.exe` and `LICENSE-age` to `bin\` only if these SHA-256 values match. On any mismatch it writes nothing.

- zip: `c56e8ce22f7e80cb85ad946cc82d198767b056366201d3e1a2b93d865be38154`
- age.exe: `90f5cc37249c06e0b302e476a8a63bcefeecd9437c192b8af33e6ff2d69558dd`
- age-plugin-batchpass.exe: `2ccb4b7834903202e91f3deec08bfd82e86827ad22e11815f0fbfdf9df61cd50`

To use age built from source instead, install Go, run `set GOBIN=%CD%\bin` and `go install filippo.io/age/cmd/age@v1.3.1 filippo.io/age/cmd/age-plugin-batchpass@v1.3.1`, then run the PyInstaller commands from `build.bat` directly (`fetch_age.py` would otherwise replace the binaries because their hashes differ).

## Tests

Run `python fetch_age.py`, then `python -m unittest discover -s tests -v` (the tests use the age in `bin\`; `AGEBOX_AGE_DIR` can point elsewhere). GitHub Actions runs them on Windows for every push and pull request, and again before every release build.

`tests/test_no_real_name.py` uses `privacy_scan.py` to check that no tracked file, images included, contains personal information. The banned words are stored only as hashes. The release build applies the same scan to the exe (including every file packed inside it) and the release notes, and the website workflow applies it to the built site. Neither publishes if anything is found.

## Website

The website (https://kelick79.github.io/K-Agebox/) is built by `make_site.py` from `site/index.html` and `site/site.css`, together with `assets/agebox.png`, the screenshots in `docs/screens/` and `CHANGELOG.md`. `.github/workflows/pages.yml` deploys it to GitHub Pages when the site sources change on `main`, when a release is published, unpublished or deleted, or when it is run manually. Its download buttons point at the files of the latest published release, and the change history shows only released versions.

- Preview locally: `python make_site.py` and open `_site/index.html`. `python make_site.py _site --release 1.1.4` shows the page as it looks for that release.
- The page loads no scripts, web fonts or trackers, which its Content-Security-Policy enforces.
- One-time setup by the repository owner: Settings > Pages > Build and deployment > Source: **GitHub Actions**.

## Opening files without agebox (no lock-in)

All you need is the official age 1.x, zstd and tar. Files have been verified to open with age 1.1.1 as well.

```
age -d -o out.tar.zst k3v9q2xw7m.age      (enter the password)
zstd -d out.tar.zst
tar xf out.tar
```

## Speed (measured on a 4-core Linux server; Windows PCs will differ)

| Data | Seal | Open | Peak memory |
|---|---|---|---|
| 1 GB incompressible | 4.5 s | 3.6 s | about 290 MB |
| 1 GB highly compressible | 1.6 s | 2.0 s | about 300 MB |
| 3 GB incompressible | 13.9 s | 10.8 s | about 290 MB |

## Good to know

- **About 0.5 to 1 s per operation**: age turns the password into a key with scrypt, which is deliberately slow to make brute-force guessing hard.
- **What is visible from outside**: the approximate total size, the file date and the fact that it is an age file (first line `age-encryption.org/v1`). Random names are hard to tell apart, so use `agebox-cli l` or keep notes. Renaming the file does not affect opening it.
- **How the password reaches age**: through the `AGE_PASSPHRASE` environment variable of the age process. It is never written to disk, but other programs running under the same Windows account could read it during the operation. Such a program could also capture keystrokes, so for a personal PC this was judged to be the same level of risk.
- **A lost password cannot be recovered.** A long password of four or more words is recommended.

## License

agebox is released under the [MIT License](LICENSE). Copyright (c) 2026 Kelick - Directed by Human.
Notices for the bundled components (age under BSD-3-Clause, python-zstandard, CustomTkinter, tkinterdnd2, Pillow, Python, Tcl/Tk, the PyInstaller bootloader and others) are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and every release includes the collected license texts (`THIRD_PARTY_LICENSES.txt`).

This software is provided as is, without warranty of any kind. If you forget the password, nobody can recover the files.

## Support

agebox is free and stays free. If it is useful to you, you can support its development through [GitHub Sponsors](https://github.com/sponsors/Kelick79).
