# Changelog

All notable changes to BloatOff. Versions follow git tags (`vX.Y.Z`);
the in-app updater compares against these tags.

## v1.2.3 — 2027-01-02

- AI Smart Select now shows its work: the provider receives each app's
  database description, answers with a per-app explanation, and the
  suggestions open in a review dialog (untick/filter before ticking)
- "All junk/bloat" requests now include CAREFUL apps, not just SAFE

## v1.2.2 — 2027-01-02

- AI Smart Select no longer freezes the UI: BYOK requests run on a
  background thread (deterministic picks tick instantly, AI picks replace
  them on arrival, validated)
- Smart Select box relabels to "Ask AI" when AI is enabled; pasting an
  API key in Settings auto-enables the AI toggle

## v1.2.1 — 2027-01-02

- Fixed frozen UI during phone detection (now a background worker),
  home-page logo/subtitle overlap (scrollable page), and Settings/History
  dialogs not opening

## v1.2.0 — 2027-01-02

- **Real app names**: labels parsed from dumpsys where available, derived
  from database reasons, camelCase splitting, and a large override map
  for commonly mangled packages (Find My Mobile, Knox SMDMS, Samsung
  Keyboard, Vivo services…)
- **Per-app restore**: tick Disabled/Removed apps to restore just those,
  mixed with removals in one run
- **Smart Select**: plain-English requests ("games over 50 MB except
  puzzle") tick matching removable apps. Deterministic offline engine,
  plus optional BYOK AI tier (OpenAI / Anthropic / OpenRouter / any
  OpenAI-compatible endpoint / local Ollama-LM Studio) — off by default,
  consent prompt shows exactly what would be sent, model picks are
  re-validated against the same safety rules
- **Scan history viewer** and **Export results** (CSV/TXT)
- **Device picker**: choose a specific ADB device when several are attached
- **Settings**: confirm-before-remove, auto-scan after connect, update
  checks on/off — persisted locally
- **GitHub updater**: checks the latest release tag on startup (toggleable)
  and announces newer versions with a download link
- Brand auto-detection extended: Motorola/Lenovo, Huawei/Honor, ASUS,
  Sony, TCL/ZTE/Nubia, Amazon brand lists; UI/log show the active list
- Fire TV / Android TV packages: 68 waste candidates added, 7 more
  TV packages hard-protected (153 protected total)
- CI: tests (unit + offscreen UI + click) run before release builds;
  releases publish `SHA256SUMS.txt`
- Docs: brand gotchas, ADB troubleshooting, disable-vs-uninstall data
  behavior, architecture/threat note, issue/PR templates

## v1.1.0 — 2027-01-01

- Logo everywhere: README, home screen, window/taskbar icon, exe icon,
  installer icon
- MIT LICENSE + CONTRIBUTING; README badges fixed (downloads badge removed)
- Inno Setup installer (`BloatOff-Setup.exe`) published by GitHub Actions
  alongside the portable zip
- Close = full stop: workers cancelled, ADB server killed; no console
  windows during scans (`CREATE_NO_WINDOW`)
- GitHub Pages site with interactive results-table preview, safety tags,
  download section and FAQ
- Demo mode removed from the app and repository

## v1.0.0 — 2027-01-01

- First public release: USB/Wi-Fi ADB scan & removal with
  SAFE/CAREFUL/KEEP tagging (UAD base + brand databases), QR-code Wi-Fi
  pairing (PC-generated, Android Studio style), "apps I use" protection,
  backup/restore, copy/save log, hardware/carrier hard-locks
