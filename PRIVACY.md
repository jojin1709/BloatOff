# Privacy Policy — BloatOff

Last updated: 2027-01-01

BloatOff is developed by **JOJIN JOHN**. This policy explains, in plain
language, what the app does with your data. Short version: **everything
stays on your PC. Nothing is uploaded, tracked, or sold — ever.**

## What BloatOff does locally

When you connect your phone, BloatOff talks to it over USB or your local
Wi-Fi using Android Debug Bridge (ADB). It reads the list of installed
apps, their sizes, and basic device info (brand, model, Android version,
storage) so it can show you the scan results.

## Data stored on your own PC

BloatOff keeps the following **only on your computer**, in
`%LOCALAPPDATA%\BloatOff\`:

- Scan history (device model, counts, sizes) and removal backup records,
  so apps you removed can be restored later
- Your "apps I use" protected list
- The last Wi-Fi address used to reconnect to your phone faster

Logs shown in the app exist only in memory unless you explicitly copy or
save them yourself.

## Smart Select has two clearly separated tiers

### Tier 1 — Built-in deterministic selection (default, always on)

- Runs **entirely on your PC**: your request text is parsed locally
  (keywords, categories, brands, sizes, exclusions) and matched against
  the app list. **No network call, no key, no provider involved.**
- This tier works identically whether or not Tier 2 is configured, and
  its picks are shown immediately while any Tier 2 request runs.
- Nothing leaves your PC in Tier 1. Ever.

### Tier 2 — Optional AI fallback (BYOK / local LLM, OFF by default)

Only if you explicitly enable it in Settings does a second tier exist:

- **Cloud BYOK providers** (OpenAI, Anthropic, OpenRouter, or any
  OpenAI-compatible gateway you point it at): only when you press
  Smart Select/Ask AI **and** confirm the consent prompt, BloatOff sends
  **to your chosen provider only**: (1) your request text, and (2) the
  list of *tickable* apps — package name, label, size, tag, and each
  app's short database description — active SAFE/CAREFUL apps that are
  not locked. That provider then processes your data under **its own**
  privacy policy and your account/key terms. Choose accordingly.
- **Local LLM endpoints** (Ollama / LM Studio / llama.cpp on
  `localhost`, with your own GGUF model): the same payload goes only to
  a server on your own machine/network. No key is needed and nothing
  leaves your network for this preset.
- **Never sent in either case:** protected/"MY APP" apps, locked
  essentials, device model/serials, accounts, files, or logs.
- Your API key (Tier 2 cloud only) is stored only in this PC's BloatOff
  settings database and transmitted only to your configured endpoint
  over HTTPS. The model's reply is treated as an untrusted suggestion:
  every pick is re-validated locally against the same safety rules
  (locked/protected apps can never be ticked) before anything is selected.
- **Turning Tier 2 off** (uncheck *Enable AI Smart Select* in Settings)
  stops all AI calls immediately; Tier 1 keeps working exactly as before.
  Deleting the settings rows from the local database removes the key too.

## What never happens

- No accounts, no sign-up, no ads
- No analytics, telemetry, tracking, or fingerprinting
- No cloud storage, crash reporting, or data sharing with third parties
- No network calls except: (1) optionally downloading Google's official
  Android platform-tools (ADB) if ADB is missing, (2) local-network
  communication with your own phone over ADB/Wi-Fi, (3) the optional
  update check against this repository's GitHub releases (toggleable in
  Settings), and (4) Tier 2 AI requests **only** if you enable BYOK AI
  Smart Select — see the two-tier section above

## Your control

- Delete `%LOCALAPPDATA%\BloatOff` at any time to erase everything
  BloatOff has stored. Uninstalling BloatOff leaves that folder in place
  by design, so your restore backups survive an reinstall — delete it
  manually if you want it gone.
- Closing BloatOff stops its background workers and the ADB server it used.

## Children

BloatOff is a desktop utility for people who own and configure their
phones. It is not directed at children, and collects no personal data
from anyone.

## Changes

Material changes to this policy will be reflected in this file in the
repository, with an updated date.
