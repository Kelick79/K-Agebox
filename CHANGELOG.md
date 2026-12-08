# Changelog

The version is set in one place, `version.py`. For a new version, raise it there and add a section here. The release workflow creates the `vX.Y.Z` tag, and the section becomes the release notes. Changes not released yet are collected under **Unreleased** and move into the next version's section.

## Unreleased

The app works as before. Its web page moved from a release file to a website.

- New website on GitHub Pages: https://kelick79.github.io/K-Agebox/ with download buttons for the latest release, screenshots, features, security notes, how to verify a download and the change history. It is built by `make_site.py` from `site/` and deployed by `.github/workflows/pages.yml`, and it updates by itself when a release is published or the site sources change on `main`.
- Releases no longer include the `agebox-intro-v<version>.html` page (`make_intro.py` was removed).
- Sponsor links: `.github/FUNDING.yml` shows GitHub's Sponsor button on the repository, and the website and README link to [GitHub Sponsors](https://github.com/sponsors/Kelick79).
- The website is a static page with no scripts, web fonts or trackers, enforced by a Content-Security-Policy, and it passes `privacy_scan.py` before every deployment.

## v1.1.4 (2026-12-07)

First version of the public repository. The app itself works as before.

- Added the MIT license (`LICENSE`) and third-party notices (`THIRD_PARTY_NOTICES.md`). Every release also includes the collected license texts of the packages used in the build (`THIRD_PARTY_LICENSES.txt`) and `SHA256SUMS.txt`.
- The repository no longer contains age executables. At build time `fetch_age.py` downloads the official age v1.3.1 Windows release and checks its SHA-256. Earlier versions bundled age built from the same v1.3.1 source; now the official release binaries are used unchanged.
- A privacy scan (`privacy_scan.py`) checks every file in the repository and every release file (exe, intro page, release notes). A release is not published if anything is found.
- Build hardening: Python packages are installed from a hash-pinned lock file (`requirements-lock.txt`), GitHub Actions are pinned to commit SHAs, and the job that installs packages has a read-only token.
- Releases are created as drafts by default and published after checking. Tests run on Windows for every push and pull request.
- Documentation, the intro page and the exe file properties are now in English (the app UI still supports 10 languages). The exe copyright field mentions the MIT License.
- New English screenshots, rendered from the real GUI code on a virtual display by `tools/make_screens.py` (no personal desktop can appear in them). `SECURITY.md` explains how to report vulnerabilities privately.

## v1.1.3 (2026-12-07)

Repository and documentation cleanup. The app works as before.

- Replaced an example path in the README with a generic one.
- Added a test that checks the repository files (`tests/test_no_real_name.py`).
- Settings stay in `%APPDATA%\agebox`, so existing installs keep working.

## v1.1.2 (2026-12-05)

- Unified the author credit as **Kelick - Directed by Human**: exe file properties (company, copyright), the bottom-right corner of the window, `agebox-cli --version`, the intro page and the README.

## v1.1.1 (2026-12-05)

Indicators that help avoid typing the wrong password.

- A brass-colored notice appears in the password dialog **when Caps Lock is on**.
- It also shows **a non-English input state**: Korean, Japanese and Chinese IMEs only in Hangul, Hiragana or Chinese mode, and non-Latin keyboards such as Russian or Greek whenever selected. Latin keyboards such as German or French show nothing.
- If the password **contains non-English characters**, a note says it works in agebox but may not open with other age tools.
- Sealing still asks for the password twice, and now **shows live whether both fields match**. The Seal button stays disabled until they do. Opening asks once.
- Added four new strings in all 10 languages and five tests for the input state logic.

## v1.1.0 (2026-12-05)

The UI is available in 10 languages.

- Languages: English, 한국어, 日本語, 简体中文, 繁體中文, Español, Deutsch, Français, Português (Brasil), Русский. Right-to-left languages such as Arabic and Hebrew are not included because the layout breaks.
- The app starts in the Windows display language, or in English when that language is not supported or cannot be detected. The top-right list lets you choose, and the choice is saved in `%APPDATA%\agebox\settings.json`.
- Each language uses a Windows default font (Malgun Gothic for Korean, Yu Gothic UI for Japanese, Microsoft YaHei UI for Simplified Chinese, Microsoft JhengHei UI for Traditional Chinese, Segoe UI otherwise).
- Command line (`agebox-cli`) messages and errors follow the same language and can be changed with e.g. `AGEBOX_LANG=ko`.
- Passwords are normalized to Unicode NFC before they are passed to age, so the same characters typed as different bytes count as the same password. ASCII passwords are unchanged, and older files are retried with the password exactly as typed if the normalized one does not match.
- Strings live in the `locales` folder, one file per language. Missing strings fall back to English.
- The release build runs the unit tests with the real Windows age.exe first.

## v1.0.0 (2026-12-03)

First stable version.

- Archives files and folders with tar, compresses with zstd and encrypts the whole stream with the official age (v1.3.1, scrypt passphrase mode). Everything is streamed, so memory use stays flat regardless of file size.
- The result has a random name (like `k3v9q2xw7m.age`); original names, folder structure and sizes exist only inside the encryption.
- Wrong passwords and damaged files are rejected and nothing is left behind. Existing names are never overwritten; `(1)` is added instead.
- UI: a time capsule design (gunmetal and brass) built with CustomTkinter. It follows the Windows light/dark setting and supports drag and drop as well as buttons.
- Icon: an original design of a gunmetal capsule with brass bands and a dial lock (`make_icon.py`).
- Worker threads never touch the UI directly and hand results over through a queue, so the window never freezes.
- The version appears in the exe file properties (Details tab).
- Command line: `agebox-cli c / x / l`, `--version`.
