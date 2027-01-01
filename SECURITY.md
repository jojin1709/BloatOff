# Security — BloatOff

## Reporting a vulnerability

Please report security issues **privately** — do not open a public issue
with exploit details.

- Preferred: GitHub **private vulnerability reporting** on this repository
  (Security tab → "Report a vulnerability"), or
- Open a minimal public issue asking for a private contact channel,
  without including exploit steps.

Please include: affected version, steps to reproduce, and impact.
We aim to acknowledge reports within a few days and ship fixes as new
tagged releases.

## Security design (what the app does to stay safe)

- **No root required.** BloatOff uses official ADB shell commands
  (`pm list`, `pm disable-user`, `pm uninstall --user 0`) against a
  phone **you** connected and authorized via Android USB/Wi-Fi debugging.
- **Nothing runs elevated.** The installer is per-user (no admin rights),
  and the app never asks for administrator privileges.
- **ADB is official tooling.** If ADB is missing, the app downloads
  Google's official platform-tools. No third-party binaries are bundled
  beyond that.
- **Local-only data.** Scan history, backups and preferences live in
  `%LOCALAPPDATA%\BloatOff` on your PC. No telemetry, no cloud sync.
- **Protective defaults.** Essential Android/Google/hardware services are
  hard-locked and can never be ticked; user-installed apps are never
  auto-selected; "apps I use" protections are enforced at removal time
  as well as in the UI.
- **Reversibility first.** Removal writes a backup record first, and
  every removed app can be restored from inside the app.

## Architecture & threat-model note

- **Scope of stored state.** The SQLite database (scan history, removal
  backups, protected-apps list, settings) lives only in
  `%LOCALAPPDATA%\BloatOff` on the user's PC. Logs exist in memory unless
  the user copies/saves them. Nothing is transmitted by the app itself.
- **Subprocess surface.** The app runs the bundled/system `adb.exe` with
  fixed argument lists (never a shell string built from user input).
  Package names fed back into `pm` commands come from the phone's own
  `pm list` output; Android restricts package names to `[A-Za-z0-9._]`,
  and every command runs without shell interpretation.
- **No privilege escalation.** The app runs as the interactive user,
  installs per-user without admin rights, and never requests elevation.
  ADB itself is the privileged path (by design, with the phone owner's
  explicit USB/Wi-Fi debugging consent).
- **Network calls are enumerable:** (1) optional one-time download of
  Google platform-tools if ADB is missing, (2) GitHub release check for
  updates (api.github.com, user-toggleable), (3) local-network mDNS/TCP
  to the user's own phone, and (4) only if the user explicitly enables
  BYOK AI Smart Select, HTTPS requests to the provider endpoint the user
  configured. No telemetry embeds anywhere.
- **AI output is untrusted input.** BYOK model replies are treated as
  suggestions only: picks are intersected with the tickable-candidate
  list and re-checked against locked/protected/category rules before
  anything is ticked. Only tickable apps' package/label/size/tag are
  ever sent — never protected apps or device identifiers.

## Release integrity

Releases are built by GitHub Actions from this repository
(PyInstaller + Inno Setup) and published as GitHub Release assets
together with a `SHA256SUMS.txt` file. CI runs the full test suite
before building release artifacts. Builds are currently **unsigned**,
so Windows SmartScreen may show a warning on first run — verify you
downloaded the installer from the official GitHub Release page for this
repository, and compare its SHA-256 hash against `SHA256SUMS.txt`
before bypassing SmartScreen.

## Out of scope

- Issues in third-party dependencies: please also report them upstream;
  we will update pinned versions promptly.
- "Vulnerabilities" that require an already-compromised PC or a phone
  with debugging authorized to an attacker (that is full device control
  by design of ADB itself — only enable USB/Wi-Fi debugging on devices
  and networks you trust, and turn it off when not in use).
