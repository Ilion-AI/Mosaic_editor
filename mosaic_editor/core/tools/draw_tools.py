# -*- coding: utf-8 -*-
"""Brush, eraser, pipette and line tools (ТЗ 5.2)."""
from PyQt6.QtCore import Qt

from .. import config
from .base_tool import BaseTool, bresenham_line
from ..commands.cell_commands import CellsChangeCommand, FillCommand


class _StrokeTool(BaseTool):
    """Common logic: press-drag-release stroke committed as one command."""

    def __init__(self, context):
        super().__init__(context)
        self._deltas = []
        self._last = None
        self._drawing = False

    def activated(self):
        self.ctx.scene.set_tool_preview(None)

    def press(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or cell is None:
            return
        self._drawing = True
        self._deltas = []
        self._last = cell
        self._paint(cell)
        self.ctx.scene.set_tool_preview(None)

    def move(self, cell, buttons, modifiers):
        if not self._drawing or cell is None:
            return
        # Fill gaps when the mouse jumps over several cells
        if self._last is not None and cell != self._last:
            for c in bresenham_line(self._last[0], self._last[1],
                                    cell[0], cell[1]):
                self._paint(c)
        self._last = cell

    def release(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or not self._drawing:
            return
        self._drawing = False
        if self._deltas:
            self.ctx.execute_command(CellsChangeCommand(self.ctx.project.data,
                                                        self._deltas, self.name),
                                     reexecute=False)
        self._deltas = []
        self._last = None

    def _paint(self, cell):
        x, y = cell
        if not self.ctx.project.data.in_bounds(x, y):
            return
        old = self.ctx.project.data.get_cell(x, y)
        new = self._new_value()
        if old == new:
            return
        self.ctx.project.data.set_cell(x, y, new)
        self._deltas.append((x, y, old, new))

    def _new_value(self):  # pragma: no cover - abstract
        raise NotImplementedError


class BrushTool(_StrokeTool):
    """Кисть (ТЗ 5.2.1)."""
    name = config.TOOL_BRUSH

    def _new_value(self):
        return self.ctx.current_color()


class EraserTool(_StrokeTool):
    """Ластик (ТЗ 5.2.3)."""
    name = config.TOOL_ERASER

    def _new_value(self):
        return None


class PipetteTool(BaseTool):
    """Пипетка (ТЗ 5.2.2): pick the color of a painted cell."""
    name = config.TOOL_PIPETTE

    def press(self, cell, button, modifiers):
        if cell is None or button != Qt.MouseButton.LeftButton:
            return
        color = self.ctx.project.data.get_cell(*cell)
        if color is not None:
            self.ctx.set_current_color(color, from_tool=True)

    def move(self, cell, buttons, modifiers):
        color = self.ctx.project.data.get_cell(*cell) if cell else None
        self.ctx.scene.set_tool_preview(None)
        self.ctx.status_hint(color)


class LineTool(BaseTool):
    """Линия по Брезенхэму (ТЗ 5.2.5)."""
    name = config.TOOL_LINE

    def __init__(self, context):
        super().__init__(context)
        self._start = None

    def press(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or cell is None:
            return
        self._start = cell
        self.ctx.scene.set_tool_preview(("line", cell, cell))

    def move(self, cell, buttons, modifiers):
        if self._start is not None and cell is not None:
            self.ctx.scene.set_tool_preview(("line", self._start, cell))

    def release(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or self._start is None:
            return
        if cell is None:
            cell = self._start
        deltas = []
        for (x, y) in bresenham_line(self._start[0], self._start[1],
                                     cell[0], cell[1]):
            if not self.ctx.project.data.in_bounds(x, y):
                continue
            old = self.ctx.project.data.get_cell(x, y)
            new = self.ctx.current_color()
            if old != new:
                deltas.append((x, y, old, new))
        self._start = None
        self.ctx.scene.set_tool_preview(None)
        if deltas:
            self.ctx.execute_command(CellsChangeCommand(
                self.ctx.project.data, deltas, self.name), reexecute=False)


class FillTool(BaseTool):
    """Заливка (flood fill, ТЗ 5.2.4)."""
    name = config.TOOL_FILL

    def press(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or cell is None:
            return
        data = self.ctx.project.data
        if not data.in_bounds(*cell):
            return
        region = data.flood_region(*cell)
        color = self.ctx.current_color()
        deltas = []
        for (x, y) in region:
            old = data.get_cell(x, y)
            if old != color:
                deltas.append((x, y, old, color))
        if deltas:
            self.ctx.execute_command(FillCommand(data, deltas),
                                     reexecute=False)
