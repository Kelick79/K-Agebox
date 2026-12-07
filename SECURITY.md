# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.
Report them privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**
(GitHub private vulnerability reporting). Only the maintainer can see the report.

If that button is not available, open an issue titled "Security contact request" **without any details**,
and the maintainer will set up a private channel (for example a temporary private security advisory) with you.

Useful details: the agebox version (`agebox-cli --version`), Windows version, steps to reproduce, and what an attacker
could gain. Please never include real passwords or real encrypted files.

## Scope

- In scope: how agebox handles passwords, archives, temporary files and extraction paths (for example path traversal
  when opening an archive), the build and release pipeline, and the integrity of release files.
- Out of scope: the cryptography of age itself. agebox does not implement cryptography and calls the official age.
  Please report age issues to the [age project](https://github.com/FiloSottile/age/security).
- Known and documented trade-off: the password is passed to the age process through the `AGE_PASSPHRASE` environment
  variable, which other programs running under the same Windows account could read during an operation
  (see "Good to know" in the README).

## Supported versions

Only the latest release receives fixes.

## Verifying a release

Each release includes `SHA256SUMS.txt`. Releases are built by GitHub Actions from the tagged commit
(`.github/workflows/release.yml`); age is the official v1.3.1 release, checked by SHA-256 in `fetch_age.py`.
