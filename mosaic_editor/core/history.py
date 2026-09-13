# -*- coding: utf-8 -*-
"""HistoryManager -- Undo/Redo stack, up to 3000 steps (ТЗ 5.9)."""
from PyQt6.QtCore import QObject, pyqtSignal

from .. import config


class HistoryManager(QObject):
    """Command stack with bounded depth (Command pattern, ТЗ 7.4)."""

    changed = pyqtSignal()          # stack shape changed (enable/disable UI)
    action_performed = pyqtSignal()  # a new action was pushed (autosave count)

    def __init__(self, max_steps=config.MAX_UNDO_STEPS, parent=None):
        super().__init__(parent)
        self._max = int(max_steps)
        self._undo = []
        self._redo = []

    # ------------------------------------------------------------------
    def push(self, command, execute=True):
        """Execute *command* and record it.  Clears the redo branch."""
        if execute:
            command.redo()
        self._undo.append(command)
        if len(self._undo) > self._max:
            del self._undo[0:len(self._undo) - self._max]
        self._redo.clear()
        self.changed.emit()
        self.action_performed.emit()

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def undo_text(self):
        return self._undo[-1].name if self._undo else ""

    def redo_text(self):
        return self._redo[-1].name if self._redo else ""

    def undo(self):
        if not self._undo:
            return None
        cmd = self._undo.pop()
        cmd.undo()
        self._redo.append(cmd)
        self.changed.emit()
        return cmd

    def redo(self):
        if not self._redo:
            return None
        cmd = self._redo.pop()
        cmd.redo()
        self._undo.append(cmd)
        self.changed.emit()
        return cmd

    def clear(self):
        self._undo.clear()
        self._redo.clear()
        self.changed.emit()

    def __len__(self):
        return len(self._undo)
