# -*- coding: utf-8 -*-
"""Crash guard: logging, exception hook and faulthandler (ТЗ 8.2/8.3).

PyQt6 terminates the whole process via qFatal() when a Python exception
escapes a Qt slot.  In a windowed .exe that looks like "the app hangs and
closes" with no trace.  This module routes every exception to a log file
(and, when interactive, a message box) so a single failed operation can
never kill the session, and leaves a full trace on disk for analysis.
"""
import faulthandler
import logging
import os
import sys
import tempfile
import threading
import traceback

from PyQt6.QtCore import QtMsgType, qInstallMessageHandler

_installed = False
_log_handle = None


def log_dir():
    from . import config
    d = os.path.join(config.appdata_dir(), "logs")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = os.path.join(tempfile.gettempdir(), "MosaicEditor-logs")
        os.makedirs(d, exist_ok=True)
    return d


def log_path():
    return os.path.join(log_dir(), "mosaic_editor.log")


def logger():
    return logging.getLogger("mosaic_editor")


def _qt_message(mode, _context, message):
    try:
        if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            logger().error("Qt: %s", message)
        elif mode == QtMsgType.QtWarningMsg:
            logger().warning("Qt: %s", message)
        else:
            logger().debug("Qt: %s", message)
    except Exception:
        pass


def _excepthook(exc_type, exc, tb):
    """sys.excepthook that LOGS instead of letting PyQt6 call qFatal().

    PyQt6 checks whether sys.excepthook was replaced: when it has been,
    the hook is called instead of aborting the process, so returning from
    this function keeps the application alive.
    """
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        logger().critical("Unhandled exception:\n%s", text)
    except Exception:
        pass
    try:
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance()
        if app is not None and not app.closingDown():
            def _show():
                try:
                    box = QMessageBox(
                        QMessageBox.Icon.Critical,
                        "Mosaic Editor",
                        "An internal error occurred (it has been logged):\n"
                        "%s: %s\n\nLog file:\n%s"
                        % (exc_type.__name__, exc, log_path()))
                    box.exec()
                except Exception:
                    pass
            QTimer.singleShot(0, _show)
    except Exception:
        pass


def _thread_excepthook(args):
    try:
        logger().error("Thread exception: %r",
                       "".join(traceback.format_exception(
                           args.exc_type, args.exc_value,
                           args.exc_traceback)))
    except Exception:
        pass


def install():
    """Install logging + hooks.  Safe to call multiple times."""
    global _installed, _log_handle
    if _installed:
        return
    _installed = True
    handler = logging.FileHandler(log_path(), encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)-7s %(message)s"))
    lg = logger()
    lg.setLevel(logging.INFO)
    lg.addHandler(handler)
    lg.propagate = False
    try:
        _log_handle = open(log_path(), "ab")
        faulthandler.enable(file=_log_handle)
    except Exception:
        pass
    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook
    qInstallMessageHandler(_qt_message)
    from . import config
    logger().info("=== session start (pid %s, frozen=%s, v%s) ===",
                  os.getpid(), config.is_frozen(), config.APP_VERSION)
