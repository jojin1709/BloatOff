"""Offscreen UI smoke test: demo scan -> results populated -> screenshot."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def main():
    app = QApplication(sys.argv)
    win = MainWindow(demo=True)
    win.show()

    def check():
        rows = win.model.rowCount()
        waste = sum(1 for a in win.apps if a.category in ("safe", "careful"))
        protected = [a for a in win.apps if a.protected]
        print(f"ROWS={rows} WASTE={waste} HERO={win.hero_big.text()}")
        print(f"HERO_SUB={win.hero_sub.text()}")
        print(f"PROTECTED={len(protected)} {[a.package for a in protected]}")
        # "My Apps" filter shows exactly the protected apps
        win.set_filter("myapps")
        myapps_rows = win.proxy.rowCount()
        win.set_filter("all")
        print(f"MYAPPS_ROWS={myapps_rows}")
        win.model.select_safe()
        sel = win.model.checked_items()
        print(f"SELECTED_SAFE={len(sel)}")
        leaked = [a.package for a in sel if a.protected or a.locked]
        print(f"PROTECTED_LEAKED_INTO_SELECT_SAFE={leaked}")
        win.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui-smoke.png"))
        # Refresh button + right-click protect toggle (set_app_protected)
        refresh_ok = "Refresh" in win.btn_rescan.text()
        target = next((a for a in win.apps if a.category == "safe" and not a.protected), None)
        toggle_ok = False
        if target is not None:
            win.set_app_protected(target.package, True)
            stored = target.package in win.store.protected_set()
            win.model.select_safe()
            excluded = target.package not in win.model.checked
            toggle_ok = bool(stored and excluded and target.locked)
            win.set_app_protected(target.package, False)  # restore demo state
            print(f"PROTECT_TOGGLE pkg={target.package} stored={stored} excluded={excluded}")
        print(f"REFRESH_BTN_OK={refresh_ok}")  # ascii-safe: cp1252 consoles choke on the symbol
        ok = (rows >= 20 and waste > 0 and len(sel) > 0
              and "safe bloat" in win.hero_big.text()
              and len(protected) >= 1 and myapps_rows == len(protected)
              and not leaked and refresh_ok and toggle_ok
              and hasattr(win, "btn_home_results"))
        print("SMOKE_PASS" if ok else "SMOKE_FAIL")
        app.exit(0 if ok else 1)

    QTimer.singleShot(3500, check)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
