<p align="center"><img src="assets/bloat-off-logo.png" width="220" alt="BloatOff logo"></p>
<h1 align="center">BloatOff</h1>
<p align="center"><strong>Remove phone bloat from your PC</strong><br>Your new phone came full of waste apps. Connect it here, see every bloat app, remove them in minutes — safely, with restore.</p>
<p align="center"><img src="https://img.shields.io/github/v/release/jojin1709/BloatOff" alt="Latest release"> <img src="https://img.shields.io/github/downloads/jojin1709/BloatOff/total" alt="Total downloads"> <img src="https://img.shields.io/badge/platform-Windows%2010%2F11%2064--bit-555555" alt="Windows 10 and 11, 64-bit"> <img src="https://img.shields.io/badge/phone-Android%20%7C%20no%20root%20needed-3DDC84" alt="Android, no root needed"></p>

BloatOff scans your Android phone over USB or Wi-Fi ADB and tags every pre-installed app **SAFE**, **CAREFUL**, or **KEEP** using the Universal Android Debloater list plus curated per-brand databases (Samsung, Xiaomi, OPPO, Vivo, Motorola, Huawei, ASUS, Sony, TCL and more). Tick the waste, press remove, and get your storage back — every removal is backed up first and can be restored with one click. Apps you use daily (WhatsApp, Facebook, your banking apps…) can be locked forever as **MY APP** so they can never be deleted by mistake.

No root. No accounts. No uploads. Everything stays on your PC.

> **Works on your real phone:** connect by USB cable, or pair over Wi-Fi by scanning a QR code BloatOff shows on your PC with your phone camera — the same flow Android Studio uses. After pairing, BloatOff finds your phone, shows its real model/Android/storage, and starts scanning automatically.

Please search existing [issues](https://github.com/jojin1709/BloatOff/issues) before opening a report. If one matches your problem, add your details there — a copied log from the app (there's a **Copy Log** button on the working page) helps enormously.

[Download latest release](https://github.com/jojin1709/BloatOff/releases/latest) · [Getting started](#getting-started) · [Features](#features) · [How it works](#how-it-works) · [Safety tags](#safety-tags-what-they-mean) · [FAQ](#faq)

> **Official downloads only:** get BloatOff from [this repository's Releases page](https://github.com/jojin1709/BloatOff/releases). Do not download BloatOff installers or repackaged builds from other websites or mirrors. Builds are not code-signed yet, so Windows SmartScreen may warn on first run — verify the download came from this page.

## Features

- **One-click scan of the whole phone** — 297 typical apps in seconds, streamed live into a fast virtualized table (name, package, size, type, tag, status)
- **Honest tags, not guesses** — SAFE (known bloat, remove freely), CAREFUL (probably bloat, check first), KEEP (essential or installed by you), MY APP (you use it — locked forever)
- **Protect the apps you use** — right-click any app → "I use this — protect it", or bulk-pick in "Choose apps I use…". Popular apps (WhatsApp, Facebook, Instagram, YouTube…) are auto-protected on first scan. Protected apps can never be ticked or removed, not even by "Select all Safe"
- **Wi-Fi pairing by QR code** — BloatOff shows a QR code; scan it from *Wireless debugging → Pair device with QR code* on the phone. No typing IP addresses, ports, or 6-digit codes (manual entry still available as fallback)
- **Remove with automatic fallback** — Disable first (fully reversible); if the phone refuses, BloatOff automatically tries Uninstall-for-user keeping app data, and shows you the phone's exact answer per app
- **Restore anything, any time** — every removal is recorded in a local backup list; "Restore All Removed" brings apps back, and only apps the phone actually restored leave the pending list
- **Hardware stays safe** — Qualcomm/MediaTek/carrier services (IMS, QCRIL, carrier config, SIM services…) and a 146-package protected core list are hard-locked in the classifier and can never be removed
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

Tests:

```powershell
py -m unittest discover -s tests -v
```

## Project structure

- `main.py` — entry point
- `ui.py` — PySide6 windows, workers, table model, filters, dialogs
- `adb_engine.py` — ADB detect/scan/disable/restore, QR pairing, mDNS discovery
- `classifier.py` — SAFE/CAREFUL/KEEP rules, brand databases, protected + hardware hard-locks
- `models.py` — app item model and popular-app protection list
- `storage.py` — local SQLite: scans, backups, protected apps
- `qr_pair.py` — QR code generation/decoding helpers
- `bloatdb/*.json` — per-brand bloat lists (`uad.json` = Universal Android Debloater base)
- `scripts/` — one-time database converters (`convert_uad.py`, `add_user_list.py`)
- `packaging/BloatOff.iss` — Inno Setup installer script
- `tests` — unit tests, offscreen UI smoke and real-mouse-click tests

## Contributing, support and security

Bug reports and PRs are welcome — include the app's copied log (Working page → **Copy Log**) and your phone model/Android version. Please follow the [Security Policy](SECURITY.md) for vulnerabilities: report privately through GitHub, never with public exploit details.

## License and attribution

BloatOff is developed by **JOJIN JOHN**. Use is governed by the [Terms & Conditions / Disclaimer](TERMS.md) — the software is provided "as is", without warranty; remove apps at your own risk, always keep backups. See also the [Privacy Policy](PRIVACY.md).

BloatOff builds on the [Universal Android Debloater](https://github.com/0x192/universal-android-debloater) package lists and Google's official Android platform-tools (ADB). Android is a trademark of Google LLC. All manufacturer names (Samsung, Xiaomi, OPPO, Vivo, Motorola, ASUS, Sony, Huawei, TCL, ZTE, Amazon…) belong to their respective owners. This is an independent project and is not affiliated with any of them.

## Star history

<a href="https://gitstars.io/repo/github/jojin1709/BloatOff">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://gitstars.io/api/embed/gitstars.svg?provider=github&repo=jojin1709/BloatOff&theme=dark&range=90d&metric=stars">
    <img alt="GitHub star history for jojin1709/BloatOff" src="https://gitstars.io/api/embed/gitstars.svg?provider=github&repo=jojin1709/BloatOff&theme=light&range=90d&metric=stars">
  </picture>
</a>
