"""Linux App Drawer entry point."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .apps import scan_apps
from .config import Config
from .ui.theme import build_qss
from .ui.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Linux App Drawer")
    app.setOrganizationName("linux-app-drawer")
    app.setStyleSheet(build_qss())

    cfg = Config()
    apps = scan_apps()
    if not apps:
        print("No applications found - is this a desktop system?", file=sys.stderr)

    window = MainWindow(cfg, apps)
    window.show()
    return app.exec()
