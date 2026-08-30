# -*- coding: utf-8 -*-
"""Concrete commands for cell operations (ТЗ 7.2 core/commands)."""
from .base_command import BaseCommand


class CellsChangeCommand(BaseCommand):
    """Generic batch change: a list of (x, y, old_color, new_color) deltas.

    Used directly for group operations (fill selection, delete, cut) and as
    the commit unit for freehand strokes.
    """

    def __init__(self, data, deltas, name="cells"):
        self.data = data
        self.deltas = [tuple(d) for d in deltas if d[2] != d[3]]
        self.name = name

    def redo(self):
        self.data.apply_deltas([(x, y, o, n) for x, y, o, n in self.deltas])

    def undo(self):
        self.data.apply_deltas([(x, y, n, o) for x, y, o, n in self.deltas])


class PaintCellCommand(CellsChangeCommand):
    """Paint a single cell with a color (ТЗ paint_command)."""

    def __init__(self, data, x, y, color):
        old = data.get_cell(x, y)
        super().__init__(data, [(x, y, old, tuple(color))], name="paint")
        self.x, self.y = x, y


class EraseCellCommand(CellsChangeCommand):
    """Erase a single cell (ТЗ erase_command)."""

    def __init__(self, data, x, y):
        old = data.get_cell(x, y)
        super().__init__(data, [(x, y, old, None)], name="erase")
        self.x, self.y = x, y


class FillCommand(CellsChangeCommand):
    """Flood fill / fill-region command (ТЗ fill_command)."""

    def __init__(self, data, deltas):
        super().__init__(data, deltas, name="fill")


class PasteCommand(BaseCommand):
    """Paste a set of relative cells at an anchor point (ТЗ paste_command).

    Transparent (None) buffer cells never overwrite existing cells.  When
    *overwrite* is False, painted target cells are kept as well.
    """

    def __init__(self, data, cells, ax, ay, overwrite=True, name="paste"):
        """cells: dict[(dx, dy)] -> (r, g, b); ax/ay: anchor cell."""
        self.data = data
        self.cells = dict(cells)
        self.ax, self.ay = ax, ay
        self.overwrite = bool(overwrite)
        self.name = name
        self._deltas = self._build()

    def _build(self):
        """Candidate deltas; transparent buffer cells are skipped."""
        deltas = []
        for (dx, dy), color in self.cells.items():
            if color is None:
                continue  # transparent never overwrites (ТЗ 5.3.3)
            x, y = self.ax + dx, self.ay + dy
            if not self.data.in_bounds(x, y):
                continue
            old = self.data.get_cell(x, y)
            deltas.append((x, y, old, color))
        return deltas

    def targets(self):
        """Absolute target cells that this command would paint."""
        return [(x, y) for x, y, _o, _n in self._deltas]

    def conflicts(self):
        """Number of painted cells that would be overwritten."""
        return sum(1 for x, y, o, _n in self._deltas if o is not None)

    def redo(self):
        deltas = self._deltas if self.overwrite else \
            [(x, y, o, n) for x, y, o, n in self._deltas if o is None]
        self.data.apply_deltas(deltas)

    def undo(self):
        self.data.apply_deltas([(x, y, n, o) for x, y, o, n in self._deltas])


class CanvasResizeCommand(BaseCommand):
    """Resize the canvas keeping painted cells (ТЗ 2.2)."""

    def __init__(self, data, new_w, new_h):
        self.data = data
        self.old_w, self.old_h = data.width, data.height
        self.new_w, self.new_h = int(new_w), int(new_h)
        self.name = "resize"
        self.removed = None  # filled on first redo()

    def redo(self):
        removed = self.data.set_size(self.new_w, self.new_h)
        if self.removed is None:
            self.removed = removed

    def undo(self):
        self.data.set_size(self.old_w, self.old_h)
        if self.removed:
            self.data.apply_deltas([(x, y, None, c)
                                    for x, y, c, _n in self.removed])


class GroupCommand(BaseCommand):
    """Macro command: a sequence of commands applied as one (ТЗ 7.2)."""

    def __init__(self, commands, name="group"):
        self.commands = list(commands)
        self.name = name

    def redo(self):
        for c in self.commands:
            c.redo()

    def undo(self):
        for c in reversed(self.commands):
            c.undo()

    def __len__(self):
        return len(self.commands)
