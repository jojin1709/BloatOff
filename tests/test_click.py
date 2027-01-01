"""Reproduce checkbox/button clicking with real mouse events (offscreen QTest)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from test_ui_smoke import inject_results
from ui import MainWindow


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()
    inject_results(win)
    app.processEvents()

    def check():
        print("BEFORE checked =", len(win.model.checked))
        # find first SAFE, unprotected row in proxy (protected apps must not toggle)
        proxy = win.proxy
        target_row = None
        for r in range(proxy.rowCount()):
            src = proxy.mapToSource(proxy.index(r, 0))
            it = win.model.items[src.row()]
            if it.category == "safe" and not it.locked:
                target_row = r
                break
        print("TARGET PROXY ROW =", target_row)
        idx = proxy.index(target_row, 0)
        rect = win.table.visualRect(idx)
        center = rect.center()
        print("RECT =", rect, "CENTER =", center)
        print("FLAGS =", proxy.flags(idx))
        QTest.mouseClick(win.table.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, QPoint(center))
        app.processEvents()
        print("AFTER CLICK checked =", len(win.model.checked), win.model.checked)
        clicked_ok = len(win.model.checked) == 1
        # try the Select-all-Safe button with a real click
        QTest.mouseClick(win.btn_select_safe, Qt.MouseButton.LeftButton)
        app.processEvents()
        print("AFTER BUTTON CLICK checked =", len(win.model.checked))
        leaked = [p for p in win.model.checked
                  if any(a.package == p and a.protected for a in win.apps)]
        print("PROTECTED_LEAKED =", leaked)
        ok = clicked_ok and len(win.model.checked) > 0 and not leaked
        print("CLICK_PASS" if ok else "CLICK_FAIL")
        app.exit(0 if ok else 1)

    QTimer.singleShot(3500, check)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
