# -*- coding: utf-8 -*-
"""Pytest configuration: offscreen Qt environment.

When the sandbox needs LD_LIBRARY_PATH stubs (Linux CI without OpenGL),
re-exec pytest once with the right environment.
"""
import os
import sys

STUB_DIR = os.environ.get("MOSAIC_QT_STUBS", "/home/user/.qt-stubs")


def _ensure_env():
    if os.name == "nt":
        return
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_NO_GLIB", "1")
    if os.path.isdir(STUB_DIR) and STUB_DIR not in \
            os.environ.get("LD_LIBRARY_PATH", ""):
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = STUB_DIR + ":" + \
            env.get("LD_LIBRARY_PATH", "")
        env["MOSAIC_TESTS_REEXECED"] = "1"
        os.execve(sys.executable,
                  [sys.executable, "-m", "pytest"] + sys.argv[1:], env)


_ensure_env()

import pytest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
