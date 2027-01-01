# Contributing to BloatOff

Thanks for helping make phones less bloated. Developed by **JOJIN JOHN**.

## Getting started

You need Windows 10/11 (64-bit) and Python 3.12:

```powershell
py -m pip install -r requirements.txt
py download_adb.py    # once — fetches Google platform-tools
py main.py
```

## Before you open a PR

1. Run the tests — all must pass:
   ```powershell
   py -m unittest discover -s tests -v
   $env:QT_QPA_PLATFORM="offscreen"; py tests\test_ui_smoke.py
   $env:QT_QPA_PLATFORM="offscreen"; py tests\test_click.py
   ```
2. Keep changes focused; one topic per PR.
3. New or changed behavior needs a test where practical (engine/classifier
   logic is unit-tested; UI behavior is covered by the smoke/click tests).
4. Never weaken the safety rules to make a test pass: protected packages,
   hardware/carrier hard-locks, and "apps I use" protections are features,
   not obstacles.
5. Adding packages to the bloat databases? Put new finds in the right
   place — per-brand JSON in `bloatdb/`, or the extra list that feeds
   `bloatdb/user_list.json` — and say which device you verified them on.
   When in doubt classify as CAREFUL, never SAFE.

## Reporting bugs

Open an issue with: phone model, Android version, USB or Wi-Fi mode, what
you clicked, and the app's log (Working page → **Copy Log**). Screenshots
of the results page help.

## Security issues

Do **not** open a public issue with exploit details — follow
[SECURITY.md](SECURITY.md) for private reporting.

## License

By contributing you agree your contribution is licensed under the
project's [MIT License](LICENSE) and covered by the
[Terms & Conditions / Disclaimer](TERMS.md).
