# -*- coding: utf-8 -*-
"""Pattern ghost -- translucent floating cells during paste (ТЗ 4.4.4 layer 9,
5.3.2, 5.6.3)."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QGraphicsItem


class GhostItem(QGraphicsItem):
    """Semi-transparent preview of cells anchored at a cell position."""

    OPACITY = 0.55

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cells = {}     # (dx, dy) -> (r, g, b)
        self._anchor = (0, 0)
        self._w = 0
        self._h = 0
        self.setZValue(90)
        self.setVisible(False)

    # ------------------------------------------------------------------
    def set_cells(self, cells, width, height):
        self.prepareGeometryChange()
        self._cells = dict(cells)
        self._w = int(width)
        self._h = int(height)
        self.setVisible(bool(self._cells))

    def clear(self):
        self.prepareGeometryChange()
        self._cells = {}
        self.setVisible(False)

    def has_cells(self):
        return bool(self._cells)

    def set_anchor(self, ax, ay):
        self.prepareGeometryChange()
        self._anchor = (int(ax), int(ay))

    @property
    def anchor(self):
        return self._anchor

    @property
    def size(self):
        return self._w, self._h

    # -- transforms (ТЗ 5.6.3г) ----------------------------------------
    def rotate_cw(self):
        self._cells = {((self._h - 1 - dy), dx): c
                       for (dx, dy), c in self._cells.items()}
        self._w, self._h = self._h, self._w
        self.prepareGeometryChange()

    def rotate_ccw(self):
        self._cells = {(dy, (self._w - 1 - dx)): c
                       for (dx, dy), c in self._cells.items()}
        self._w, self._h = self._h, self._w
        self.prepareGeometryChange()

    def flip_h(self):
        self._cells = {((self._w - 1 - dx), dy): c
                       for (dx, dy), c in self._cells.items()}
        self.prepareGeometryChange()

    def flip_v(self):
        self._cells = {(dx, (self._h - 1 - dy)): c
                       for (dx, dy), c in self._cells.items()}
        self.prepareGeometryChange()

    # ------------------------------------------------------------------
    def boundingRect(self):
        if not self._cells:
            return QRectF()
        ax, ay = self._anchor
        return QRectF(ax - 0.5, ay - 0.5, self._w + 1.0, self._h + 1.0)

    def paint(self, painter, option, widget=None):
        if not self._cells:
            return
        ax, ay = self._anchor
        painter.save()
        painter.setOpacity(self.OPACITY)
        for (dx, dy), color in self._cells.items():
            painter.fillRect(ax + dx, ay + dy, 1.0, 1.0, QColor(*color))
        painter.setOpacity(1.0)
        pen = QPen(QColor("#1E88E5"))
        pen.setCosmetic(True)
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(ax, ay, self._w, self._h))
        painter.restore()
