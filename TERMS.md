# Terms & Conditions and Disclaimer — BloatOff

Last updated: 2027-01-01 · Developer: **JOJIN JOHN**

By downloading or using BloatOff you agree to these terms. If you do not
agree, do not use the software.

## What BloatOff is

BloatOff is a free, open-source Windows utility that lists pre-installed
Android apps on a phone you connect via ADB (USB or Wi-Fi) and lets you
disable/uninstall them for your user profile, with restore support.
It is an independent project and is **not affiliated with, endorsed by,
or sponsored by** Google, Samsung, Xiaomi, OPPO, Vivo, Motorola, ASUS,
Sony, Huawei, TCL, ZTE, Amazon, or any other manufacturer named in its
bloat databases. Android is a trademark of Google LLC; all other product
names belong to their respective owners and are used only descriptively
to identify packages.

## Use at your own risk — no warranty

THE SOFTWARE IS PROVIDED **"AS IS"**, WITHOUT WARRANTY OF ANY KIND —
express or implied, including merchantability, fitness for a particular
purpose, and non-infringement. The developer is **not liable** for any
damage, data loss, malfunction, boot problems, missed notifications,
broken features, warranty claims, or any other loss arising from use of
this software, to the maximum extent permitted by law.

## Your responsibilities

- **You own the phone and the PC.** Only connect devices you own or are
  authorized to administer, and only on networks you trust. ADB gives
  the connected PC deep control over the phone — treat the connection
  like plugging in a trusted cable.
- **Removing apps has consequences.** Even apps tagged SAFE can affect a
  feature you use. Read the per-app reason in the detail pane, heed
  CAREFUL / KEEP / MY APP tags, and protect the apps you use. Some apps
  (e.g. Find My Mobile, Knox enrollment) cannot be removed by ADB at
  all; the phone will refuse, and the app will tell you.
- **Back up first.** BloatOff records every removal and can restore it,
  but restores are best-effort: uninstalling can reset an app's data
  despite keep-data flags, carrier/manufacturer behavior varies by
  device and Android version, and a reset phone may lose restore
  records. Keep your own backups of anything important.
- **Updates and support.** Removing update, carrier, or framework
  components can break future system updates or carrier features (calls,
  SMS, VoLTE, hotspot). Hardware/radio/carrier services are hard-locked
  by BloatOff for this reason; do not bypass those protections.
- **Rules and law.** You are responsible for complying with your device
  manufacturer's terms, your carrier terms, employer policies (e.g.
  managed/Knox devices), and applicable law. Do not use BloatOff on
  devices you do not own or on managed devices without authorization.

## Availability and changes

The developer may change, suspend, or discontinue the software or these
terms at any time. Releases may be unsigned; always download from the
official repository's GitHub Releases and verify hashes where provided.

## Liability limit

To the maximum extent permitted by law, in no event shall the developer
be liable for indirect, incidental, special, or consequential damages,
or for any loss of data, profits, or phone functionality, arising from
use of or inability to use the software — even if advised of the
possibility of such damages.

## Privacy

See [PRIVACY.md](PRIVACY.md). In short: all data stays on your PC.

## Contact

Open an issue on this GitHub repository for questions or reports (use
private vulnerability reporting for security issues — see
[SECURITY.md](SECURITY.md)).
