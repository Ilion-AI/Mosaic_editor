# -*- coding: utf-8 -*-
"""MosaicScene -- virtualized scene rendering (ТЗ 4.4.4, 7.5.1).

Only visible cells / grid lines are painted.  Layers (bottom to top):
white background, reference image, painted cells, grid, bold grid,
center guides, numbering, selection overlay, paste ghost.
"""
from PyQt6.QtCore import QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QGraphicsScene

from ... import config
from .grid_renderer import draw_grid
from .pattern_ghost import GhostItem
from .reference_layer import draw_reference
from .selection_overlay import SelectionOverlay

HEADER = 1.8     # header margin around the canvas, cells
OUTER = 1.0      # extra space around, cells


class MosaicScene(QGraphicsScene):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self._tool_preview = None
        self._prev_preview_rect = None

        self._anim_timer = QTimer(self)
        self._anim_timer.start(220)
        self.selection_overlay = SelectionOverlay()
        self.selection_overlay.start_animation(self._anim_timer)
        self.addItem(self.selection_overlay)
        self.ghost = GhostItem()
        self.addItem(self.ghost)

        self.setSceneRect(-HEADER - OUTER, -HEADER - OUTER,
                          project.data.width + 2 * (HEADER + OUTER),
                          project.data.height + 2 * (HEADER + OUTER))
        self.setBackgroundBrush(QColor("#F2F2F2"))

    # ------------------------------------------------------------------
    def set_canvas_size(self, w, h):
        self.setSceneRect(-HEADER - OUTER, -HEADER - OUTER,
                          w + 2 * (HEADER + OUTER), h + 2 * (HEADER + OUTER))
        self.update()

    def update_region(self, rect):
        """Repaint a cell-coordinate region after data changes."""
        if rect is None:
            self.update()
            return
        self.update(QRectF(rect.x() - 1, rect.y() - 1,
                           rect.width() + 2, rect.height() + 2))

    # ------------------------------------------------------------------
    # Tool previews (line / select rect / move ghost)
    # ------------------------------------------------------------------
    def set_tool_preview(self, preview):
        old = self._tool_preview
        self._tool_preview = preview
        for p in (old, preview):
            if p is None:
                continue
            kind = p[0]
            if kind == "rect":
                self.update(QRectF(p[1]).adjusted(-2, -2, 2, 2))
            elif kind == "line":
                cells = p[1], p[2]
                rect = QRect(min(cells[0][0], cells[1][0]),
                             min(cells[0][1], cells[1][1]),
                             abs(cells[0][0] - cells[1][0]) + 1,
                             abs(cells[0][1] - cells[1][1]) + 1)
                self.update(QRectF(rect).adjusted(-2, -2, 2, 2))
            elif kind == "ghost":
                cells, anchor = p[1], p[2]
                w = max((dx for dx, _dy in cells), default=0) + 1
                h = max((dy for _dx, dy in cells), default=0) + 1
                self.update(QRectF(anchor[0] - 2, anchor[1] - 2,
                                   w + 4, h + 4))

    @property
    def tool_preview(self):
        return self._tool_preview

    # ------------------------------------------------------------------
    def visible_cells(self):
        """QRect of cells currently visible in the view (ТЗ 7.5.1)."""
        views = self.views()
        if not views:
            return QRect(0, 0, self.project.data.width,
                         self.project.data.height)
        view = views[0]
        vp = view.viewport().rect()
        visible = view.mapToScene(vp).boundingRect()
        rect = visible.intersected(QRectF(0, 0, self.project.data.width,
                                          self.project.data.height)).toRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return QRect()
        return rect

    # ------------------------------------------------------------------
    def drawBackground(self, painter, rect):
        data = self.project.data
        views = self.views()
        view_scale = views[0].transform().m11() if views else 20.0

        painter.save()
        painter.setClipRect(rect)
        # 1) white canvas background (ТЗ 4.4.4 layer 1)
        canvas = QRectF(0, 0, data.width, data.height)
        painter.fillRect(canvas, Qt.GlobalColor.white)

        visible = self.visible_cells()
        if visible.isEmpty():
            painter.restore()
            return

        # 2) reference image (layer 2)
        draw_reference(painter, self.project, data.width, data.height, rect)

        # 3) painted cells (layer 3) -- virtualized
        self._draw_cells(painter, visible)

        # 4-7) grid, bold grid, center guides, numbering
        draw_grid(painter, self.project, view_scale, visible,
                  data.width, data.height,
                  show_numbers=True,
                  show_center=self.project.grid.show_center_lines)

        # 5.5) color symbols in cells (ТЗ 5.5.2)
        if getattr(self.project.grid, "show_symbols", False) and \
                view_scale >= config.SYMBOL_MIN_CELL_PX:
            self._draw_symbols(painter, visible, view_scale)

        painter.restore()

    def _draw_cells(self, painter, visible):
        data = self.project.data
        if not len(data):
            return
        x0, y0 = visible.left(), visible.top()
        x1, y1 = visible.right(), visible.bottom()
        n_visible = (x1 - x0 + 1) * (y1 - y0 + 1)
        if len(data) * 2 < n_visible:
            # sparse: iterate painted cells only
            for x, y, color in data.all_cells():
                if x0 <= x <= x1 and y0 <= y <= y1:
                    painter.fillRect(QRectF(x, y, 1.0, 1.0),
                                     QColor(*color))
        else:
            get = data.get_cell
            cache = {}
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    c = get(x, y)
                    if c is None:
                        continue
                    brush = cache.get(c)
                    if brush is None:
                        brush = cache[c] = QColor(*c)
                    painter.fillRect(QRectF(x, y, 1.0, 1.0), brush)

    def _draw_symbols(self, painter, visible, view_scale):
        symbol_map = self.project.symbol_map()
        if not symbol_map:
            return
        font = painter.font()
        font.setPixelSize(max(6, int(view_scale * 0.55)))
        painter.setFont(font)
        painter.setPen(QColor("#000000"))
        x0, y0 = visible.left(), visible.top()
        x1, y1 = visible.right(), visible.bottom()
        get = self.project.data.get_cell
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                c = get(x, y)
                if c is None:
                    continue
                sym = symbol_map.get(c)
                if sym:
                    painter.drawText(QRectF(x, y, 1.0, 1.0),
                                     Qt.AlignmentFlag.AlignCenter, sym)

    # ------------------------------------------------------------------
    def drawForeground(self, painter, rect):
        preview = self._tool_preview
        if not preview:
            return
        painter.save()
        kind = preview[0]
        if kind == "rect":
            painter.setPen(self._dash_pen("#1E88E5"))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(preview[1]))
        elif kind == "line":
            from ...core.tools.base_tool import bresenham_line
            color = QColor(*self.project.current_color)
            for (x, y) in bresenham_line(preview[1][0], preview[1][1],
                                         preview[2][0], preview[2][1]):
                painter.fillRect(QRectF(x, y, 1, 1).intersected(
                    QRectF(0, 0, self.project.data.width,
                           self.project.data.height)), color)
            painter.setPen(self._dash_pen("#1E88E5"))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(preview[1][0], preview[1][1],
                                    preview[2][0] - preview[1][0],
                                    preview[2][1] - preview[1][1]))
        elif kind == "ghost":
            cells, anchor = preview[1], preview[2]
            painter.setOpacity(0.55)
            for (dx, dy), color in cells.items():
                painter.fillRect(anchor[0] + dx, anchor[1] + dy, 1.0, 1.0,
                                 QColor(*color))
            painter.setOpacity(1.0)
            painter.setPen(self._dash_pen("#1E88E5"))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            w = max((dx for dx, _ in cells), default=0) + 1
            h = max((dy for _, dy in cells), default=0) + 1
            painter.drawRect(QRectF(anchor[0], anchor[1], w, h))
        painter.restore()

    @staticmethod
    def _dash_pen(color):
        pen = QPen(QColor(color))
        pen.setCosmetic(True)
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DashLine)
        return pen
