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

## What never happens

- No accounts, no sign-up, no ads
- No analytics, telemetry, tracking, or fingerprinting
- No cloud storage, crash reporting, or data sharing with third parties
- No network calls except: (1) optionally downloading Google's official
  Android platform-tools (ADB) if ADB is missing, and (2) local-network
  communication with your own phone over ADB/Wi-Fi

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
