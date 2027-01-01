"""Capture README screenshots with real fonts (native grab, not offscreen).

Usage (from repo root, on a desktop session):
    py tests\capture_screenshots.py
Writes docs/assets/screenshot-results.png and screenshot-qr.png.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from test_ui_smoke import inject_results
from ui import MainWindow, WirelessDialog

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "assets")


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()
    inject_results(win)
    win._show_page(win.results_page)
    app.processEvents()

    def snap_results():
        os.makedirs(OUT, exist_ok=True)
        pix = win.grab()
        path = os.path.join(OUT, "screenshot-results.png")
        pix.save(path)
        print("saved", path, pix.width(), pix.height())

        dlg = WirelessDialog(lambda *a: (True, "ok"), lambda *a: (True, "ok"),
                             lambda *a: (True, "ok"), lambda *a: (False, "x"),
                             lambda *a, **k: (False, "x"))
        dlg.show()
        dlg._generate_qr()
        if dlg._qr_worker is not None:
            dlg._qr_worker.requestInterruption()
        app.processEvents()
        pix2 = dlg.grab()
        path2 = os.path.join(OUT, "screenshot-qr.png")
        pix2.save(path2)
        print("saved", path2, pix2.width(), pix2.height())
        dlg.reject()
        win.close()
        app.exit(0)

    QTimer.singleShot(900, snap_results)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
