# -*- coding: utf-8 -*-
"""Tools infrastructure (Strategy pattern, ТЗ 7.2 core/tools)."""


def bresenham_line(x0, y0, x1, y1):
    """All integer cells of a line from (x0, y0) to (x1, y1) (ТЗ 5.2.5)."""
    cells = []
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        cells.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy
    return cells


class BaseTool:
    """Abstract drawing tool.

    The controller (MainWindow) forwards canvas mouse events translated to
    cell coordinates.  A tool talks to the application through the *context*
    object which exposes: project, history, view, scene and helper methods
    (set_current_color, start_paste, selection, ...).
    """

    name = "base"
    cursor = None

    def __init__(self, context):
        self.ctx = context

    # lifecycle -------------------------------------------------------
    def activated(self):
        pass

    def deactivated(self):
        pass

    # input -----------------------------------------------------------
    def press(self, cell, button, modifiers):  # pragma: no cover
        pass

    def move(self, cell, buttons, modifiers):  # pragma: no cover
        pass

    def release(self, cell, button, modifiers):  # pragma: no cover
        pass
