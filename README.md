<p align="center"><img src="assets/bloat-off-logo.png" width="220" alt="BloatOff logo"></p>
<h1 align="center">BloatOff</h1>
<p align="center"><strong>Remove phone bloat from your PC</strong><br>Your new phone came full of waste apps. Connect it here, see every bloat app, remove them in minutes — safely, with restore.</p>
<p align="center"><img src="https://img.shields.io/github/v/release/jojin1709/BloatOff" alt="Latest release"> <img src="https://github.com/jojin1709/BloatOff/actions/workflows/build-release.yml/badge.svg" alt="Build & Release workflow"> <img src="https://img.shields.io/badge/platform-Windows%2010%2F11%2064--bit-555555" alt="Windows 10 and 11, 64-bit"> <img src="https://img.shields.io/badge/phone-Android%20%7C%20no%20root%20needed-3DDC84" alt="Android, no root needed"> <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></p>

BloatOff scans your Android phone over USB or Wi-Fi ADB and tags every pre-installed app **SAFE**, **CAREFUL**, or **KEEP** using the Universal Android Debloater list plus curated per-brand databases (Samsung, Xiaomi, OPPO, Vivo, Motorola, Huawei, ASUS, Sony, TCL and more). Tick the waste, press remove, and get your storage back — every removal is backed up first and can be restored with one click. Apps you use daily (WhatsApp, Facebook, your banking apps…) can be locked forever as **MY APP** so they can never be deleted by mistake.

No root. No accounts. No uploads. Everything stays on your PC.

> **Works on your real phone:** connect by USB cable, or pair over Wi-Fi by scanning a QR code BloatOff shows on your PC with your phone camera — the same flow Android Studio uses. After pairing, BloatOff finds your phone, shows its real model/Android/storage, and starts scanning automatically.

Please search existing [issues](https://github.com/jojin1709/BloatOff/issues) before opening a report. If one matches your problem, add your details there — a copied log from the app (there's a **Copy Log** button on the working page) helps enormously.

[Download latest release](https://github.com/jojin1709/BloatOff/releases/latest) · [Getting started](#getting-started) · [Features](#features) · [How it works](#how-it-works) · [Safety tags](#safety-tags-what-they-mean) · [FAQ](#faq)

## See it running

The [project website](https://jojin1709.github.io/BloatOff/) has a live, working preview of the results table at the top of the page — tick apps, try **Select all Safe** and **Unselect All** right in your browser (locked rows behave exactly like the real app). The full [bloatware package list](https://jojin1709.github.io/BloatOff/#bloatware-list) the app uses is browsable there too, filterable by brand and tag, with copy/download for reuse.

> **Official downloads only:** get BloatOff from [this repository's Releases page](https://github.com/jojin1709/BloatOff/releases). Do not download BloatOff installers or repackaged builds from other websites or mirrors. Builds are not code-signed yet, so Windows SmartScreen may warn on first run — verify the download came from this page and compare its SHA-256 hash against the release's `SHA256SUMS.txt` before bypassing SmartScreen.

## Features

- **One-click scan of the whole phone** — hundreds of apps in seconds, streamed live into a fast virtualized table (name, package, size, type, tag, status)
- **Honest tags, not guesses** — SAFE (known bloat, remove freely), CAREFUL (probably bloat, check first), KEEP (essential or installed by you), MY APP (you use it — locked forever)
- **Protect the apps you use** — right-click any app → "I use this — protect it", or bulk-pick in "Choose apps I use…". Popular apps (WhatsApp, Facebook, Instagram, YouTube…) are auto-protected on first scan. Protected apps can never be ticked or removed, not even by "Select all Safe"
- **Wi-Fi pairing by QR code** — BloatOff shows a QR code; scan it from *Wireless debugging → Pair device with QR code* on the phone. No typing IP addresses, ports, or 6-digit codes (manual entry still available as fallback)
- **Remove with automatic fallback** — Disable first (fully reversible); if the phone refuses, BloatOff automatically tries Uninstall-for-user keeping app data, and shows you the phone's exact answer per app
- **Restore anything, any time** — every removal is recorded in a local backup list; "Restore All Removed" brings apps back, and only apps the phone actually restored leave the pending list
- **Hardware stays safe** — Qualcomm/MediaTek/carrier services (IMS, QCRIL, carrier config, SIM services…) and a 153-package protected core list are hard-locked in the classifier and can never be removed
- **Works for every major brand** — Samsung, Xiaomi/Redmi/POCO, OPPO/Realme/OnePlus, Vivo/iQOO, Motorola/Lenovo, Google/Pixel, Huawei/Honor, Tecno/Infinix, ASUS, Sony, TCL/ZTE/Nubia databases built on the Universal Android Debloater list (5,425 packages) plus curated extra lists
- **Private by design** — local SQLite only (`%LOCALAPPDATA%\BloatOff`), no telemetry, no accounts, no cloud. Closing the app stops its workers and the ADB server — nothing runs in the background, no terminal windows pop up
- **Fast by design** — 3 batched ADB calls per scan, background threads, instant mDNS discovery session, early-exit port scan fallback

## Getting started

### Requirements

- Windows 10 (21H2 or newer) or Windows 11, 64-bit
- An Android phone you own (Android 11+ for Wi-Fi QR pairing; USB works on older versions too)
- The same Wi-Fi network for phone and PC when using wireless pairing
- Internet only if ADB must be auto-downloaded (the Setup.exe already bundles it)

### Installation

1. Download [**BloatOff-Setup.exe**](https://github.com/jojin1709/BloatOff/releases/latest) from the latest release.
2. Run the installer — per-user install, no admin rights needed. A portable `BloatOff-windows.zip` (no install) is attached to each release too.
3. Optional but recommended: right-click any app in the results later and protect the ones you use daily.

### Connect your phone

**USB (simplest first time):**

1. On the phone: Settings → About phone → tap **Build number** 7 times (Developer Options ON).
2. Developer Options → **USB debugging ON**.
3. Plug in the USB cable, tap **Allow USB debugging** on the phone.
4. In BloatOff press **Detect My Phone**, then **Scan My Phone**.

**Wi-Fi (no cable, QR pairing):**

1. Phone: Settings → Developer Options → **Wireless debugging ON**.
2. In BloatOff: **Connect via Wi-Fi → Generate QR**.
3. On the phone: **Pair device with QR code**, point the camera at the QR on your PC screen.
4. Go back to the main Wireless debugging screen and leave it open — BloatOff pairs, connects, shows your phone, and starts scanning by itself.

### Remove bloat safely

1. Press **↻ Refresh** any time to re-scan the phone for a fully fresh list.
2. Filter by tag (All / Safe / Careful / Keep / My Apps) or search by name/package. Sort by size to find the big wins first.
3. Protect anything you use: right-click → **"✓ I use this — protect it"**.
4. Tick apps to remove (or **Select all Safe**), press **Remove Selected**, choose Disable (recommended) or Uninstall.
5. Read the per-app log — every line tells you exactly what the phone did. Copy it with **Copy Log** if you need help.
6. Changed your mind? **Restore All Removed** brings everything back.

## Safety tags — what they mean

| Tag | Meaning | Can it be removed? |
| --- | --- | --- |
| **SAFE** (sky) | Known bloat from the UAD/brand databases. Safe to remove. | Yes — tick it |
| **CAREFUL** (amber) | Probably bloat, but check first — removing it may affect a feature you use. | Yes — tick manually only, never auto-selected |
| **KEEP** (red) | Essential system service, on the do-not-remove list, or installed by you. | Essential/do-not-remove apps are locked; apps *you* installed can be ticked manually if you truly don't want them |
| **MY APP** (sky) | You told BloatOff you use this app. | **Never** — locked, skipped by every bulk action |

Some apps the phone itself protects (Find My Mobile, Knox enrollment) refuse both disable and uninstall over ADB. BloatOff marks those **"Can't remove"** and shows the phone's exact reason — nothing is broken, and no tool can remove them without root.

## How it works

BloatOff talks to your phone with official ADB shell commands — the same mechanism Android Studio and Universal Android Debloater use. No root, no custom firmware, no phone-side app to install.

```text
BloatOff (your PC)
        ↓  USB or Wi-Fi ADB (pair by QR code)
Android phone (shell user)
        ↓
pm list packages  ·  du sizes  ·  dumpsys details   →   classified locally
        ↓
pm disable-user  /  pm uninstall -k --user 0        →   backed up + restorable
```

Priority for every tag: your protected list and the hard-locked core/hardware lists always win, then brand databases, generic list, UAD list, then the extra user list. Unknown pre-installed apps default to CAREFUL — never auto-safe.

### Disable vs. uninstall — what happens to your data?

- **Disable** (`pm disable-user --user 0`): the app disappears and stops running, but **everything stays** — app data, accounts, and settings are untouched. Re-enabling restores it exactly as it was. This is the default and fully reversible.
- **Uninstall for this user** (`pm uninstall -k --user 0`): the app package is removed for your profile (system partition copy remains, so BloatOff can reinstall it). The `-k` flag deliberately **keeps app data**, so a later restore brings your data back — but the app itself is gone meanwhile, including its widgets, accounts in Settings, and any background components other apps expect. If the phone refuses Disable for a persistent app, BloatOff automatically falls back to this — the log tells you per app.
- Either way BloatOff records a backup first, and apps the phone protects (Find My Mobile, Knox, Vivo `DELETE_FAILED_USER_RESTRICTED` services…) refuse both — marked **Can't remove** with the phone's exact reason.

### Known manufacturer gotchas

| Brand / OS | Watch out for |
| --- | --- |
| **Samsung One UI** | Find My Mobile (`fmm`) and Knox enrollment refuse all ADB removal — expected, not a bug. Don't remove the default launcher (`com.sec.android.app.launcher`, CAREFUL) unless a replacement home app is installed. |
| **Xiaomi HyperOS / MIUI** | Removing the default launcher or updater components can loop the home screen or block OTA updates; `com.xiaomi.xmsf` (service framework) is CAREFUL for this reason. |
| **OPPO / Realme ColorOS, OnePlus OxygenOS** | `com.oppo.ota` and ROM update services are CAREFUL — removing them breaks system updates. Console/engineering apps may be restricted (`DELETE_FAILED_USER_RESTRICTED`). |
| **Vivo / iQOO Funtouch & OriginOS** | Many core Vivo services (push, daemon, ABE, COTA…) physically refuse uninstall with `DELETE_FAILED_USER_RESTRICTED` — BloatOff marks them Can't remove. Nothing is wrong with your phone. |
| **Fire TV / Android TV** | The TV launcher and Live TV inputs are hard-protected; removing stock launchers leaves TV with no home screen. Ads/metrics/trial apps around them are the safe wins. |

## FAQ

### Do I need root?

No. Everything runs over ADB's shell user, which is exactly what BloatOff needs. Root would only add risk.

### Can I get removed apps back?

Yes. Every removal is recorded before it happens. **Restore All Removed** re-enables disabled apps and reinstalls uninstalled ones (data kept where Android allows). If you reset the phone, restore records on the PC can no longer help — keep your own backups of anything important.

### Why did one app fail with "couldn't remove"?

The phone refused. Persistent Google services, Find My Mobile, and Knox components are protected by Android itself and reject disable/uninstall from ADB. The log line quotes the phone's exact reason. Leave those apps alone — they're small and harmless.

### Why is Chrome/YouTube/WhatsApp marked MY APP?

Because almost everyone uses them daily. On your first scan BloatOff auto-protects popular apps (WhatsApp, Facebook, Instagram, Telegram, YouTube, Gmail, Maps, Spotify…). If you don't use one, right-click → Unprotect, or untick it in "Choose apps I use…".

### Is my data uploaded anywhere?

No. Scan history, backups and preferences live in `%LOCALAPPDATA%\BloatOff` on your PC. No accounts, no analytics, no cloud. See [Privacy Policy](PRIVACY.md).

### Windows SmartScreen warns about the installer

Builds are not code-signed yet, so Windows may show "unknown publisher". Download only from this repository's Releases page and run the installer when you trust the source.

### The Wi-Fi QR scan doesn't connect

Keep the phone on the same Wi-Fi as the PC, screen on and unlocked, with the main Wireless debugging screen open after pairing. Increase PC screen brightness for the QR scan, and use **↻ Refresh**/**Detect** — BloatOff can rediscover a paired phone by itself.

On **guest, campus, or company Wi-Fi with AP isolation/client isolation enabled**, phones cannot discover each other at all — QR pairing and auto-discovery will fail no matter what the app does. Use your home/private network, a phone hotspot (PC joins the phone's hotspot), or a USB cable instead.

### `adb unauthorized` or the phone never appears over USB

- Unlock the phone and accept the **"Allow USB debugging?"** prompt (tick *Always allow from this computer* if you trust this PC). If no prompt appears, revoke USB debugging authorizations in Developer Options and reconnect.
- If Windows doesn't recognize the phone, install your manufacturer's USB driver (Samsung/Xiaomi/OPPO/Vivo support pages) or Google's USB driver, and avoid generic "driver updater" bundles.
- Change the USB mode on the phone from *Charge only* to *File transfer (MTP)* — some devices hide debugging in charge-only mode.
- Try a different USB port/cable; charge-only cables without data lines are the #1 silent failure.

### Does it work on Mac or Linux?

Not yet — releases are Windows-only (the installer is Inno Setup). The Python code is portable in principle and ADB works the same on macOS/Linux, but nothing is packaged or tested there. See the roadmap note in the FAQ on the website.

### What is Smart Select / the optional AI mode? (two separate tiers)

Smart Select ticks apps matching a plain-English request ("games over 50 MB", "Samsung ads junk except clock"). It has **two clearly separated tiers**:

- **Tier 1 — Built-in deterministic selection (default):** runs entirely on your PC, offline, no key, no network. Parses your request (categories, brands, sizes, exclusions) and ticks matches instantly. Nothing ever leaves your PC in this tier.
- **Tier 2 — Optional AI fallback (BYOK, off by default):** only if you enable it in Settings, Smart Select can also ask a provider *you* configure — your own OpenAI/Anthropic/OpenRouter/custom-endpoint key, or a local LLM (Ollama/LM Studio/llama.cpp with your own GGUF model) in the *same* installer, no second download. A consent prompt first shows exactly what would be sent (your request + tickable apps only — never protected apps), and the AI's answer opens in a review dialog explaining each pick before anything is ticked. Local-LLM presets send nothing off your network; cloud presets send to your chosen provider under its policy.

See [PRIVACY.md](PRIVACY.md) for the full tier-by-tier data-flow breakdown.

## Building from source

```powershell
py -m pip install -r requirements.txt
py download_adb.py        # once — fetches Google platform-tools
py main.py
```

Build the exe + installer (PyInstaller one-dir, then Inno Setup 6):

```powershell
build_exe.bat             # dist\BloatOff\BloatOff.exe (+ bundled adb.exe)
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging\BloatOff.iss
```

CI does the same on every `v*` tag: `.github/workflows/build-release.yml` builds, bundles ADB, compiles **BloatOff-Setup.exe**, and publishes it (plus a portable zip) as a GitHub Release. Manual runs from the Actions tab produce downloadable artifacts.

Tests (also run in CI before every release build):

```powershell
py -m unittest discover -s tests -v            # parsers, classifier, wireless, QR, intent/AI validation, storage/settings
$env:QT_QPA_PLATFORM="offscreen"; py tests\test_ui_smoke.py   # full window + results flow, offscreen
$env:QT_QPA_PLATFORM="offscreen"; py tests\test_click.py      # real mouse clicks: checkboxes, buttons, protection
```

`tests/` covers: ADB output parsing, SAFE/CAREFUL/KEEP classification and
hard-locks, brand auto-detection, QR payload generate/decode round-trips,
wireless pairing/connect flows (faked mDNS), port-scan early-exit, intent
matching, BYOK response validation (hallucinated/protected picks rejected),
settings/storage round-trips, and version comparison for the updater.

## Project structure

- `main.py` — entry point
- `ui.py` — PySide6 windows, workers, table model, filters, dialogs
- `adb_engine.py` — ADB detect/scan/disable/restore, QR pairing, mDNS discovery
- `classifier.py` — SAFE/CAREFUL/KEEP rules, brand databases, protected + hardware hard-locks
- `models.py` — app item model and popular-app protection list
- `storage.py` — local SQLite: scans, backups, protected apps
- `qr_pair.py` — QR code generation/decoding helpers
- `intent_select.py` — offline Smart Select intent matching (plain English → ticked apps)
- `ai_select.py` — optional BYOK AI Smart Select (OpenAI/Anthropic/OpenRouter/custom/local LLM)
- `bloatdb/*.json` — per-brand bloat lists (`uad.json` = Universal Android Debloater base)
- `scripts/` — database converters + website data generator (`build_site_data.py`, `build_brand_files.py`)
- `packaging/BloatOff.iss` — Inno Setup installer script
- `tests` — unit tests, offscreen UI smoke and real-mouse-click tests

## Contributing, support and security

Bug reports and PRs are welcome — include the app's copied log (Working page → **Copy Log**) and your phone model/Android version. Please follow the [Security Policy](SECURITY.md) for vulnerabilities: report privately through GitHub, never with public exploit details.

## License and attribution

BloatOff is developed by **JOJIN JOHN** and released under the [MIT License](LICENSE). The [Terms & Conditions / Disclaimer](TERMS.md) additionally apply: the software is provided "as is", without warranty; remove apps at your own risk, always keep backups. See also the [Privacy Policy](PRIVACY.md). Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

BloatOff builds on the [Universal Android Debloater](https://github.com/0x192/universal-android-debloater) package lists and Google's official Android platform-tools (ADB). Android is a trademark of Google LLC. All manufacturer names (Samsung, Xiaomi, OPPO, Vivo, Motorola, ASUS, Sony, Huawei, TCL, ZTE, Amazon…) belong to their respective owners. This is an independent project and is not affiliated with any of them.
