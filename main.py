import sys

from PySide6.QtWidgets import QApplication

from app.core.application import ControllerApplication


def main() -> int:
    app = QApplication(sys.argv)
    controller = ControllerApplication(app)
    controller.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
