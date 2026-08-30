# -*- coding: utf-8 -*-
"""MosaicData -- the core storage of painted cells (ТЗ 2.1, 7.5.2).

Primary storage:  dict[(x, y)] -> (r, g, b)          cell -> color
Reverse index:    dict[(r, g, b)] -> set[(x, y)]     color -> cells

Only painted cells are stored; empty cells cost nothing.  The reverse index
gives O(1) color usage counts.  Large batch operations use NumPy (flood fill
masks) and emit a single change region for repaint.
"""
from collections import deque

import numpy as np
from PyQt6.QtCore import QObject, QRect, pyqtSignal

from .. import config

Cell = tuple  # (x, y)
Color = tuple  # (r, g, b)


class MosaicData(QObject):
    """Sparse mosaic storage with change notifications."""

    #: QRect in cell coordinates covering the changed area
    cells_changed = pyqtSignal(QRect)
    canvas_resized = pyqtSignal(int, int)

    def __init__(self, width=config.DEFAULT_CANVAS_W,
                 height=config.DEFAULT_CANVAS_H, parent=None):
        super().__init__(parent)
        self._width = int(width)
        self._height = int(height)
        self._cells = {}     # (x, y) -> (r, g, b)
        self._by_color = {}  # (r, g, b) -> set[(x, y)]

    # ------------------------------------------------------------------
    # Basic properties
    # ------------------------------------------------------------------
    @property
    def width(self):
        return self._width

    @property
    def height(self):
        return self._height

    @property
    def size(self):
        return self._width, self._height

    def in_bounds(self, x, y):
        return 0 <= x < self._width and 0 <= y < self._height

    def __len__(self):
        return len(self._cells)

    # ------------------------------------------------------------------
    # Cell access
    # ------------------------------------------------------------------
    def get_cell(self, x, y):
        """Return color of the cell or None if it is empty."""
        return self._cells.get((int(x), int(y)))

    def cell_color(self, x, y):
        """Alias with a Qt-friendly name."""
        return self.get_cell(x, y)

    def _raw_set(self, x, y, color):
        """Set a cell without emitting signals.  Returns old color."""
        key = (int(x), int(y))
        if not self.in_bounds(*key):
            return None
        old = self._cells.get(key)
        if color is None:
            if old is not None:
                del self._cells[key]
                self._by_color[old].discard(key)
                if not self._by_color[old]:
                    del self._by_color[old]
        else:
            color = tuple(max(0, min(255, int(c))) for c in color)
            if old == color:
                return old
            if old is not None:
                self._by_color[old].discard(key)
                if not self._by_color[old]:
                    del self._by_color[old]
            self._cells[key] = color
            self._by_color.setdefault(color, set()).add(key)
        return old

    def set_cell(self, x, y, color):
        """Public single-cell setter.  Returns previous color."""
        old = self._raw_set(x, y, color)
        self._emit_cell(x, y)
        return old

    def apply_deltas(self, deltas):
        """Apply a batch of (x, y, old_color, new_color) tuples.

        Emits a single repaint region for the whole batch.  Used by undo /
        redo commands and bulk tools.
        """
        if not deltas:
            return
        min_x = min_y = 1 << 30
        max_x = max_y = -1
        for x, y, _old, new in deltas:
            self._raw_set(x, y, new)
            if x < min_x:
                min_x = x
            if y < min_y:
                min_y = y
            if x > max_x:
                max_x = x
            if y > max_y:
                max_y = y
        self.cells_changed.emit(QRect(min_x, min_y,
                                      max_x - min_x + 1, max_y - min_y + 1))

    def clear(self):
        """Remove all painted cells."""
        if not self._cells:
            return
        rect = QRect(0, 0, self._width, self._height)
        self._cells.clear()
        self._by_color.clear()
        self.cells_changed.emit(rect)

    def all_cells(self):
        """Iterate over (x, y, color) of painted cells."""
        for (x, y), c in self._cells.items():
            yield x, y, c

    # ------------------------------------------------------------------
    # Color usage
    # ------------------------------------------------------------------
    def used_colors(self):
        """dict color -> number of cells (ТЗ 5.8)."""
        return {c: len(s) for c, s in self._by_color.items()}

    def color_count(self, color):
        return len(self._by_color.get(tuple(color), ()))

    def color_cells(self, color):
        """Iterate over cells of the given color."""
        return iter(self._by_color.get(tuple(color), ()))

    def total_cells(self):
        return len(self._cells)

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def bounds(self):
        """Bounding QRect of painted cells (may be empty)."""
        if not self._cells:
            return QRect()
        xs = [k[0] for k in self._cells]
        ys = [k[1] for k in self._cells]
        return QRect(min(xs), min(ys), max(xs) - min(xs) + 1,
                     max(ys) - min(ys) + 1)

    # ------------------------------------------------------------------
    # Resize (ТЗ 2.2: dynamic growth up to 3000x3000)
    # ------------------------------------------------------------------
    def set_size(self, width, height):
        """Resize the canvas.

        Returns a list of (x, y, old_color, None) deltas for the cells that
        fell out of the new bounds (so the caller can make the operation
        undoable).  Emits canvas_resized and a repaint region.
        """
        width = int(width)
        height = int(height)
        width = max(config.MIN_CANVAS_SIZE, min(config.MAX_CANVAS_SIZE, width))
        height = max(config.MIN_CANVAS_SIZE,
                     min(config.MAX_CANVAS_SIZE, height))
        removed = []
        if (width, height) != (self._width, self._height):
            for (x, y) in [k for k in self._cells
                           if k[0] >= width or k[1] >= height]:
                old = self._cells[(x, y)]
                removed.append((x, y, old, None))
                del self._cells[(x, y)]
                self._by_color[old].discard((x, y))
                if not self._by_color[old]:
                    del self._by_color[old]
            self._width, self._height = width, height
            self.canvas_resized.emit(width, height)
            self.cells_changed.emit(QRect(0, 0, width, height))
        return removed

    # ------------------------------------------------------------------
    # Flood fill (ТЗ 5.2.4) -- scanline algorithm on a NumPy mask
    # ------------------------------------------------------------------
    def flood_region(self, x, y):
        """Return the list of cells connected to (x, y) that share its
        state (same color, or all unpainted cells when the cell is empty)."""
        x, y = int(x), int(y)
        if not self.in_bounds(x, y):
            return []
        mask = np.zeros((self._height, self._width), dtype=bool)
        target = self._cells.get((x, y))
        if target is None:
            coords = np.fromiter((k[1] * self._width + k[0]
                                  for k in self._cells), dtype=np.int64)
            if coords.size:
                mask.ravel()[coords] = True
            mask = ~mask  # flood the unpainted area
        else:
            coords = np.fromiter((k[1] * self._width + k[0]
                                  for k in self._by_color.get(target, ())),
                                 dtype=np.int64)
            if coords.size:
                mask.ravel()[coords] = True
        if not mask[y, x]:
            return []

        region = []
        stack = deque()
        stack.append((x, y))
        while stack:
            sx, sy = stack.pop()
            if not mask[sy, sx]:
                continue
            x0 = sx
            while x0 > 0 and mask[sy, x0 - 1]:
                x0 -= 1
            x1 = sx
            while x1 < self._width - 1 and mask[sy, x1 + 1]:
                x1 += 1
            for xi in range(x0, x1 + 1):
                mask[sy, xi] = False
                region.append((xi, sy))
            if sy > 0:
                row = mask[sy - 1]
                for xi in range(x0, x1 + 1):
                    if row[xi]:
                        stack.append((xi, sy - 1))
            if sy < self._height - 1:
                row = mask[sy + 1]
                for xi in range(x0, x1 + 1):
                    if row[xi]:
                        stack.append((xi, sy + 1))
        return region

    # ------------------------------------------------------------------
    # Snapshots
    # ------------------------------------------------------------------
    def snapshot(self):
        """Cheap copies of the storage for background autosave."""
        return {
            "width": self._width,
            "height": self._height,
            "cells": dict(self._cells),
        }

    # ------------------------------------------------------------------
    def _emit_cell(self, x, y):
        self.cells_changed.emit(QRect(int(x), int(y), 1, 1))
