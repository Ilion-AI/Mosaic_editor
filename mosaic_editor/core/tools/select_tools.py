# -*- coding: utf-8 -*-
"""Rectangle selection and move tools (ТЗ 5.3, 4.8)."""
from PyQt6.QtCore import QRect, Qt

from ... import config
from ..commands.cell_commands import CellsChangeCommand
from .base_tool import BaseTool


class SelectTool(BaseTool):
    """Прямоугольное выделение (ТЗ 5.3.1).

    Left drag defines a rectangle; Shift adds to the selection,
    Alt subtracts from it.
    """
    name = config.TOOL_SELECT

    def __init__(self, context):
        super().__init__(context)
        self._origin = None

    def press(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or cell is None:
            return
        self._origin = cell
        if not (modifiers & Qt.KeyboardModifier.ShiftModifier):
            # fresh selection unless Shift is held
            self.ctx.scene.selection_overlay.set_region(None)
        self.ctx.scene.set_tool_preview(("rect", QRect(cell[0], cell[1], 1, 1)))

    def move(self, cell, buttons, modifiers):
        if self._origin is None or cell is None:
            return
        rect = QRect(min(self._origin[0], cell[0]),
                     min(self._origin[1], cell[1]),
                     abs(cell[0] - self._origin[0]) + 1,
                     abs(cell[1] - self._origin[1]) + 1)
        self.ctx.scene.set_tool_preview(("rect", rect))

    def release(self, cell, button, modifiers):
        if button != Qt.MouseButton.LeftButton or self._origin is None:
            return
        preview = self.ctx.scene.tool_preview
        rect = None
        if preview and preview[0] == "rect":
            rect = QRect(preview[1])
        self._origin = None
        self.ctx.scene.set_tool_preview(None)
        if rect is None:
            return
        overlay = self.ctx.scene.selection_overlay
        if modifiers & Qt.KeyboardModifier.AltModifier:
            overlay.subtract(rect)
        else:
            overlay.unite(rect)
        self.ctx.selection_changed()


class MoveTool(BaseTool):
    """Перемещение (ТЗ меню Инструменты): drag the contents of the selection.

    When the press happens inside the selection, its cells are dragged to a
    new location (erase + paint applied as a single command on release).
    Otherwise the tool pans the canvas (middle button always pans too).
    """
    name = config.TOOL_MOVE

    def __init__(self, context):
        super().__init__(context)
        self._press_cell = None
        self._panning = False
        self._pan_start = None
        self._drag_cells = None      # dict (dx, dy) -> color of selection
        self._drag_origin = None     # selection top-left
        self._offset = (0, 0)

    def press(self, cell, button, modifiers):
        if button == Qt.MouseButton.MiddleButton:
            self._panning = True
            self._pan_start = self.ctx.view.mouse_pos()
            return
        if button != Qt.MouseButton.LeftButton or cell is None:
            return
        overlay = self.ctx.scene.selection_overlay
        sel = overlay.rect()
        if sel is not None and sel.contains(cell[0], cell[1]):
            self._begin_drag(cell, overlay)

    def _begin_drag(self, cell, overlay):
        data = self.ctx.project.data
        rect = overlay.rect()
        if rect is None:
            return
        cells = {}
        for y in range(rect.top(), rect.bottom() + 1):
            for x in range(rect.left(), rect.right() + 1):
                color = data.get_cell(x, y)
                if color is not None:
                    cells[(x - rect.left(), y - rect.top())] = color
        if not cells:
            return
        self._drag_origin = (rect.left(), rect.top())
        self._drag_cells = cells
        self._press_cell = cell
        self._offset = (0, 0)
        self._update_preview()

    def _update_preview(self):
        if self._drag_cells is None:
            return
        ox, oy = self._offset
        self.ctx.scene.set_tool_preview(
            ("ghost", self._drag_cells,
             (self._drag_origin[0] + ox, self._drag_origin[1] + oy)))

    def move(self, cell, buttons, modifiers):
        if self._panning:
            pos = self.ctx.view.mouse_pos()
            self.ctx.view.pan_by(pos - self._pan_start)
            self._pan_start = pos
            return
        if self._drag_cells is None or cell is None:
            return
        self._offset = (cell[0] - self._press_cell[0],
                        cell[1] - self._press_cell[1])
        self._update_preview()

    def release(self, cell, button, modifiers):
        if button == Qt.MouseButton.MiddleButton and self._panning:
            self._panning = False
            return
        if button != Qt.MouseButton.LeftButton:
            return
        if self._drag_cells is None:
            return
        data = self.ctx.project.data
        ox, oy = self._offset
        bx, by = self._drag_origin
        deltas = {}
        # erase original positions
        for (dx, dy) in self._drag_cells:
            x, y = bx + dx, by + dy
            if data.in_bounds(x, y):
                deltas[(x, y)] = (data.get_cell(x, y), None)
        # paint at the new positions
        for (dx, dy), color in self._drag_cells.items():
            x, y = bx + dx + ox, by + dy + oy
            if not data.in_bounds(x, y):
                continue
            old = deltas[(x, y)][0] if (x, y) in deltas else data.get_cell(x, y)
            deltas[(x, y)] = (old, color)
        cmd = CellsChangeCommand(
            data, [(x, y, o, n) for (x, y), (o, n) in deltas.items()],
            self.name)
        self.ctx.execute_command(cmd, reexecute=False)
        # move selection together with contents
        if ox or oy:
            overlay = self.ctx.scene.selection_overlay
            overlay.translate(ox, oy)
            self.ctx.selection_changed()
        self._drag_cells = None
        self._press_cell = None
        self._offset = (0, 0)
        self.ctx.scene.set_tool_preview(None)
