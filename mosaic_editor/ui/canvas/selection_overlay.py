# -*- coding: utf-8 -*-
"""Selection visualization: animated dashed frame (ТЗ 4.4.4 layer 8, 5.3.1)."""
from PyQt6.QtCore import QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QPen
from PyQt6.QtWidgets import QGraphicsItem


class RectRegion:
    """Tiny multi-rect region: unite / subtract / translate / bounding."""

    def __init__(self, rects=None):
        self.rects = list(rects) if rects else []

    @classmethod
    def from_rect(cls, rect):
        return cls([QRect(rect)])

    def copy(self):
        return RectRegion([QRect(r) for r in self.rects])

    def is_empty(self):
        return not self.rects

    def unite(self, rect):
        self.rects.append(QRect(rect))

    def subtract(self, cut):
        """Split every rect against *cut* (standard 4-split)."""
        cut = QRect(cut)
        out = []
        for r in self.rects:
            inter = r.intersected(cut)
            if inter.isEmpty():
                out.append(r)
                continue
            # top / bottom strips
            if inter.top() > r.top():
                out.append(QRect(r.left(), r.top(),
                                 r.width(), inter.top() - r.top()))
            if inter.bottom() < r.bottom():
                out.append(QRect(r.left(), inter.bottom() + 1,
                                 r.width(), r.bottom() - inter.bottom()))
            # left / right strips (middle band)
            y0 = inter.top()
            y1 = inter.bottom()
            if inter.left() > r.left():
                out.append(QRect(r.left(), y0,
                                 inter.left() - r.left(), y1 - y0 + 1))
            if inter.right() < r.right():
                out.append(QRect(inter.right() + 1, y0,
                                 r.right() - inter.right(), y1 - y0 + 1))
        self.rects = [r for r in out if r.width() > 0 and r.height() > 0]

    def translate(self, dx, dy):
        for r in self.rects:
            r.translate(int(dx), int(dy))

    def bounding(self):
        if not self.rects:
            return None
        rect = QRect(self.rects[0])
        for r in self.rects[1:]:
            rect = rect.united(r)
        return rect


class SelectionOverlay(QGraphicsItem):
    """Represents the current selection as a set of cell rectangles."""

    COLOR = "#1E88E5"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._region = RectRegion()
        self._phase = 0
        self.setZValue(80)
        self._timer = None  # started by the owning scene (QObject)

    def start_animation(self, scene_timer):
        """Attach a QTimer owned by the scene (QGraphicsItem is no QObject)."""
        self._timer = scene_timer
        self._timer.timeout.connect(self._advance)

    # ------------------------------------------------------------------
    def _advance(self):
        try:
            self._phase = (self._phase + 1) % 2
            self.update()
        except RuntimeError:
            # underlying C++ item already deleted
            if self._timer is not None:
                self._timer.stop()

    # ------------------------------------------------------------------
    def set_region(self, region):
        """Set RectRegion / QRect / None to clear."""
        self.prepareGeometryChange()
        if region is None:
            self._region = RectRegion()
        elif isinstance(region, RectRegion):
            self._region = region
        else:
            self._region = RectRegion.from_rect(region)

    def region(self):
        return self._region

    def unite(self, rect):
        self.prepareGeometryChange()
        self._region.unite(rect)

    def subtract(self, rect):
        self.prepareGeometryChange()
        self._region.subtract(rect)

    def translate(self, dx, dy):
        self.prepareGeometryChange()
        self._region.translate(dx, dy)

    def clear(self):
        self.set_region(None)

    def rect(self):
        """Bounding QRect or None when the selection is empty."""
        return self._region.bounding()

    def is_empty(self):
        return self._region.is_empty()

    # ------------------------------------------------------------------
    def boundingRect(self):
        b = self._region.bounding()
        if b is None:
            return QRectF()
        return QRectF(b.x() - 0.5, b.y() - 0.5, b.width() + 1.0,
                      b.height() + 1.0)

    def paint(self, painter, option, widget=None):
        if self._region.is_empty():
            return
        painter.save()
        pen = QPen(QColor(self.COLOR))
        pen.setCosmetic(True)
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DashLine if self._phase == 0
                     else Qt.PenStyle.DotLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for rect in self._region.rects:
            painter.drawRect(QRectF(rect).adjusted(-0.25, -0.25, 0.25, 0.25))
        painter.restore()
