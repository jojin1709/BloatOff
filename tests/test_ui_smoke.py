"""Offscreen UI smoke test: inject classified apps -> results populated -> screenshot."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from classifier import classify
from models import AppItem
from ui import MainWindow

# (package, is_system, size_kb) — representative mix across brands/tags.
SAMPLE = [
    ("com.google.android.youtube", True, 150000), ("com.whatsapp", False, 180000),
    ("com.android.chrome", True, 170000), ("com.google.android.gm", True, 80000),
    ("com.spotify.music", False, 90000), ("com.android.settings", True, 84000),
    ("com.google.android.gms", True, 197000), ("com.miui.systemAdSolution", True, 12000),
    ("com.xiaomi.gamecenter", True, 45000), ("com.android.egg", True, 900),
    ("com.samsung.android.fmm", True, 19000), ("com.xiaomi.smarthome", True, 60000),
    ("com.google.android.apps.maps", True, 210000), ("com.google.android.webview", True, 232000),
    ("com.samsung.android.honeyboard", True, 91000), ("com.miui.analytics", True, 5000),
    ("com.miui.msa.global", True, 8000), ("com.oppo.market", True, 30000),
    ("com.vivo.appstore", True, 55000), ("com.heytap.browser", True, 40000),
    ("com.coloros.video", True, 47000), ("com.sonyericsson.music", True, 25000),
    ("com.motorola.demo", True, 6000), ("com.huawei.browser", True, 38000),
    ("com.tcl.browser", True, 33000), ("com.asus.browser", True, 36000),
    ("com.facebook.katana", False, 250000), ("com.instagram.android", False, 190000),
]


def inject_results(win):
    """Feed classified sample apps straight into the results page (no phone)."""
    apps = []
    win.model.clear()
    for pkg, system, kb in SAMPLE:
        a = AppItem(package=pkg, system=system, size_kb=kb)
        classify(a, win.db, "generic")
        apps.append(a)
        win.model.add_item(a)  # same objects the streaming scan would add
    info = {"brand": "Samsung", "model": "SM-T220", "android": "14", "sdk": "34",
            "storage_total_kb": 23146480, "storage_used_kb": 17229288,
            "storage_free_kb": 5917092, "storage_pct": 75}
    win._on_scan_done(info, apps)


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    QTimer.singleShot(600, lambda: inject_results(win))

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
            win.set_app_protected(target.package, False)  # restore sample state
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
