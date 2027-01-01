## What changed

<!-- One or two sentences. Link related issues. -->

## Testing

- [ ] `py -m unittest discover -s tests -v` passes
- [ ] Offscreen UI smoke + click tests pass
  (`$env:QT_QPA_PLATFORM="offscreen"; py tests\test_ui_smoke.py` / `test_click.py`)
- [ ] Manually verified on a real phone (model/Android: ___), if UI/ADB-facing

## Safety check

- [ ] No protected/locked package became removable
- [ ] No new network calls except documented ones (ADB download, optional BYOK AI, update check)
- [ ] Removal backup/restore behavior unchanged or updated in docs
