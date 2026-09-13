# -*- coding: utf-8 -*-
"""AutoSaveManager -- background autosave (ТЗ 5.10, 8.1).

Two independent triggers work simultaneously:
  * a timer restarted on every user action (seconds of inactivity),
  * an action counter.

Saving never blocks the UI: a snapshot is taken on the GUI thread (a cheap
dict copy) and written by a worker thread to "<file>.tmp" which then
atomically replaces the project file.  Unnamed projects go to
<appdata>/MosaicEditor/autosave/.
"""
import datetime
import os
import glob

from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal

from .. import config
from ..db.project_db import ProjectDB


class _SaveWorker(QObject):
    finished = pyqtSignal(str, bool, str)  # path, ok, error

    def __init__(self, snapshot, path):
        super().__init__()
        self.snapshot = snapshot
        self.path = path

    def run(self):
        try:
            tmp = self.path + ".tmp"
            ProjectDB(self.path).save_snapshot(self.snapshot, tmp_path=tmp)
            self.finished.emit(self.path, True, "")
        except Exception as exc:  # pragma: no cover - defensive
            self.finished.emit(self.path, False, str(exc))


class AutoSaveManager(QObject):
    saved = pyqtSignal(str)        # path successfully written
    failed = pyqtSignal(str)       # error message

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.autosave)
        self._action_count = 0
        self._busy = False
        self._pending = False
        self._session_path = None   # single autosave file per session
        self._shutting_down = False
        self._configure()

    # ------------------------------------------------------------------
    def _configure(self):
        interval = max(0, int(self.project.autosave_interval_sec))
        self._timer.setInterval(max(5, interval) * 1000)
        if self.project.autosave_enabled and interval > 0:
            self._timer.start()

    def reconfigure(self):
        self._action_count = 0
        self._configure()

    def shutdown(self):
        """Stop autosaving and wait for a running save (prevents the
        'QThread destroyed while running' abort at exit, ТЗ 8.2)."""
        self._shutting_down = True
        self._timer.stop()
        thread = getattr(self, "_thread", None)
        if thread is not None and thread.isRunning():
            thread.quit()
            thread.wait(5000)

    # ------------------------------------------------------------------
    def on_action(self):
        """Called after each executed user action."""
        if not self.project.autosave_enabled:
            return
        # restart inactivity timer
        if int(self.project.autosave_interval_sec) > 0:
            self._timer.start()
        limit = max(0, int(self.project.autosave_interval_act))
        if limit > 0:
            self._action_count += 1
            if self._action_count >= limit:
                self._action_count = 0
                self.autosave()

    def on_timeout(self):  # pragma: no cover - timer internal
        self.autosave()

    # ------------------------------------------------------------------
    def autosave(self):
        if self._busy:
            self._pending = True
            return
        if not self.project.autosave_enabled or self._shutting_down:
            return
        self._busy = True
        snapshot = self.project._snapshot()
        if self.project.file_path:
            path = self.project.file_path
        else:
            adir = config.autosave_dir()
            os.makedirs(adir, exist_ok=True)
            if self._session_path is None:
                stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                safe = "".join(c for c in self.project.name
                               if c.isalnum() or c in "-_ ")[:40] or "untitled"
                self._session_path = os.path.join(
                    adir, "%s_%s%s" % (safe, stamp, config.FILE_EXTENSION))
            path = self._session_path
        self._thread = QThread(self)
        self._worker = _SaveWorker(snapshot, path)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_saved)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._cleanup)
        self._thread.start()

    def _on_saved(self, path, ok, error):
        self._busy = False
        if ok:
            self.saved.emit(path)
            self._cleanup_autosave_dir(path)
        else:
            self.failed.emit(error)
        if self._pending:
            self._pending = False
            self.autosave()

    def _cleanup(self):
        if self._thread is not None:
            self._thread.wait(5000)
            self._thread = None
            self._worker = None

    @staticmethod
    def _cleanup_autosave_dir(keep_path):
        """Keep only the newest AUTOSAVE_KEEP_FILES unnamed autosaves."""
        adir = config.autosave_dir()
        try:
            files = sorted(glob.glob(os.path.join(adir, "*" +
                                                  config.FILE_EXTENSION)),
                           key=os.path.getmtime, reverse=True)
            for extra in files[config.AUTOSAVE_KEEP_FILES:]:
                os.remove(extra)
        except OSError:
            pass

    @staticmethod
    def list_autosaves():
        adir = config.autosave_dir()
        try:
            files = sorted(glob.glob(os.path.join(adir, "*" +
                                                  config.FILE_EXTENSION)),
                           key=os.path.getmtime, reverse=True)
            return files
        except OSError:
            return []
