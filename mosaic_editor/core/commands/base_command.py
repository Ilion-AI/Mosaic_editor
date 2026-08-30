# -*- coding: utf-8 -*-
"""Command pattern base class for Undo/Redo (ТЗ 5.9, 7.4)."""


class BaseCommand:
    """A single undoable user action."""

    name = "command"

    def redo(self):  # pragma: no cover - abstract
        raise NotImplementedError

    def undo(self):  # pragma: no cover - abstract
        raise NotImplementedError
