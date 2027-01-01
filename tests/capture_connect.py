import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import MainWindow


def main():
    app = QApplication(sys.argv)
    win = MainWindow(demo=False)
    win.show()

    def snap():
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "connect-smoke.png")
        win.grab().save(out)
        print("saved", out)
        app.exit(0)

    QTimer.singleShot(600, snap)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
