import argparse
import sys

from PySide6.QtWidgets import QApplication

from ui import MainWindow


def main():
    parser = argparse.ArgumentParser(description="BloatOff — PC bloatware remover via ADB")
    parser.add_argument("--demo", action="store_true",
                        help="Run with a fake phone (no device/adb needed) to try the UI")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setApplicationName("BloatOff")
    window = MainWindow(demo=args.demo)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
