# -*- coding: utf-8 -*-
"""Mosaic Editor entry point (ТЗ 7.2).

Run in development:   python -m mosaic_editor        (from the repo root)
or:                   python run.py
"""
import os
import sys

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from . import config
from .i18n import instance as i18n_instance
from .i18n import set_language


def main():
    from .crash_guard import install as install_crash_guard
    install_crash_guard()
    os.makedirs(config.autosave_dir(), exist_ok=True)
    QApplication.setApplicationName(config.APP_ID)
    QApplication.setApplicationDisplayName(config.APP_NAME)
    QApplication.setOrganizationName(config.ORG_NAME)
    app = QApplication(sys.argv)
    icon_path = config.app_icon_path()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    settings = QSettings(config.ORG_NAME, config.APP_ID)
    lang = settings.value("language", "en")
    set_language(lang if lang in ("en", "ru") else "en")
    i18n_instance().language_changed.connect(
        lambda code: settings.setValue("language", code))

    from .ui.main_window import MainWindow
    win = MainWindow()
    win.show()
    win.view.fit_canvas()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
