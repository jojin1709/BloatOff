import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import WirelessDialog


def main():
    app = QApplication(sys.argv)
    dlg = WirelessDialog(lambda *a: (True, "ok"), lambda *a: (True, "ok"),
                         lambda *a: (True, "ok"), lambda *a: (False, "x"),
                         lambda *a, **k: (False, "x"))
    dlg.show()
    dlg._generate_qr()
    # stop the polling worker (no phone in test env)
    if dlg._qr_worker is not None:
        dlg._qr_worker.requestInterruption()

    def snap():
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qr-smoke.png")
        dlg.grab().save(out)
        print("saved", out, "pixmap_null=", dlg.qr_label.pixmap() is None)
        app.exit(0)

    QTimer.singleShot(700, snap)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
