# -*- coding: utf-8 -*-
"""MosaicView -- QGraphicsView with zoom, pan and tool event routing
(ТЗ 4.4, 5.12)."""
from PyQt6.QtCore import QPoint, QPointF, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QCursor, QPainter
from PyQt6.QtWidgets import QApplication, QGraphicsView

from ... import config

PATTERN_MIME = "application/x-mosaic-pattern"


class MosaicView(QGraphicsView):
    #: hover position changed; QPoint(-1,-1) when outside the canvas
    cell_hover = pyqtSignal(object)
    #: tool input (cell, button/modifiers)
    cell_pressed = pyqtSignal(object, object, object)
    cell_moved = pyqtSignal(object, object, object)
    cell_released = pyqtSignal(object, object, object)
    zoom_changed = pyqtSignal(float)
    #: keyboard events while a paste ghost is active
    paste_arrow = pyqtSignal(int, int)     # dx, dy
    paste_apply = pyqtSignal()
    paste_cancel = pyqtSignal()
    pattern_dropped = pyqtSignal(str, str, object)  # folder, file, cell

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.paste_mode = False
        self._panning = False
        self._pan_start = QPoint()
        # NOTE: do NOT set the view's backgroundBrush here -- in Qt 6 it
        # suppresses the scene's drawBackground() entirely.  The scene
        # draws its own background in MosaicScene.drawBackground.

    # ------------------------------------------------------------------
    # Zoom (ТЗ 5.12.1)
    # ------------------------------------------------------------------
    def cell_size(self):
        return self.transform().m11()

    def set_zoom(self, cell_px, anchor_view_pos=None):
        cell_px = max(config.MIN_ZOOM, min(config.MAX_ZOOM, float(cell_px)))
        if anchor_view_pos is None:
            anchor_view_pos = self.viewport().rect().center()
        before = self.mapToScene(anchor_view_pos)
        k = cell_px / self.transform().m11()
        self.scale(k, k)
        after = self.mapToScene(anchor_view_pos)
        delta = after - before
        self.translate(delta.x(), delta.y())
        self.zoom_changed.emit(self.cell_size())

    def zoom_in(self):
        self.set_zoom(self.cell_size() * config.ZOOM_STEP)

    def zoom_out(self):
        self.set_zoom(self.cell_size() / config.ZOOM_STEP)

    def zoom_reset(self):
        self.set_zoom(config.DEFAULT_ZOOM)

    def fit_canvas(self):
        w = self.scene().width()
        h = self.scene().height()
        vw = self.viewport().width() - 4
        vh = self.viewport().height() - 4
        if w <= 0 or h <= 0 or vw <= 0 or vh <= 0:
            return
        k = min(vw / w, vh / h)
        k = max(config.MIN_ZOOM, min(config.MAX_ZOOM, k))
        self.set_zoom(k)

    # ------------------------------------------------------------------
    # Pan helpers (ТЗ 5.12.2)
    # ------------------------------------------------------------------
    def mouse_pos(self):
        return self.mapFromGlobal(QCursor.globalPos())

    def pan_by(self, delta):
        self.scroll(delta.x(), delta.y())

    # ------------------------------------------------------------------
    # Coordinate helpers
    # ------------------------------------------------------------------
    def cell_at(self, view_pos):
        """Cell under a viewport position or None (ТЗ 5.12.3)."""
        scene_pos = self.mapToScene(view_pos)
        x = int(scene_pos.x())
        y = int(scene_pos.y())
        data = self.scene().project.data
        if 0 <= x < data.width and 0 <= y < data.height:
            return (x, y)
        return None

    def center_cell(self):
        sp = self.mapToScene(self.viewport().rect().center())
        data = self.scene().project
        x = min(max(0, int(sp.x())), data.data.width - 1)
        y = min(max(0, int(sp.y())), data.data.height - 1)
        return (x, y)

    # ------------------------------------------------------------------
    # Qt events
    # ------------------------------------------------------------------
    def wheelEvent(self, event):
        modifiers = event.modifiers()
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            factor = config.ZOOM_STEP if delta > 0 else 1.0 / config.ZOOM_STEP
            self.set_zoom(self.cell_size() * factor,
                          event.position().toPoint())
            event.accept()
            return
        # default: vertical scroll, Shift -> horizontal (ТЗ 5.12.2)
        bar = self.horizontalScrollBar() if \
            (modifiers & Qt.KeyboardModifier.ShiftModifier) else \
            self.verticalScrollBar()
        bar.setValue(bar.value() - event.angleDelta().y())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._panning = True
            self._pan_start = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        cell = self.cell_at(event.position().toPoint())
        self.cell_pressed.emit(cell, event.button(), event.modifiers())
        event.accept()

    def mouseMoveEvent(self, event):
        cell = self.cell_at(event.position().toPoint())
        self.cell_hover.emit(cell)
        if self._panning:
            delta = event.position().toPoint() - self._pan_start
            self._pan_start = event.position().toPoint()
            self.pan_by(delta)
            event.accept()
            return
        self.cell_moved.emit(cell, event.buttons(), event.modifiers())
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton and self._panning:
            self._panning = False
            self.unsetCursor()
            event.accept()
            return
        cell = self.cell_at(event.position().toPoint())
        self.cell_released.emit(cell, event.button(), event.modifiers())
        event.accept()

    def leaveEvent(self, event):
        self.cell_hover.emit(None)
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        if self.paste_mode:
            key = event.key()
            steps = 10 if (event.modifiers() &
                           Qt.KeyboardModifier.ShiftModifier) else 1
            arrows = {
                Qt.Key.Key_Left: (-steps, 0),
                Qt.Key.Key_Right: (steps, 0),
                Qt.Key.Key_Up: (0, -steps),
                Qt.Key.Key_Down: (0, steps),
            }
            if key in arrows:
                self.paste_arrow.emit(*arrows[key])
                event.accept()
                return
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.paste_apply.emit()
                event.accept()
                return
            if key == Qt.Key.Key_Escape:
                self.paste_cancel.emit()
                event.accept()
                return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Drag & drop of patterns (ТЗ 5.6.3а)
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(PATTERN_MIME):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(PATTERN_MIME):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasFormat(PATTERN_MIME):
            data = bytes(event.mimeData().data(PATTERN_MIME)).decode("utf-8")
            folder, _, file = data.partition("|")
            cell = self.cell_at(event.position().toPoint())
            self.pattern_dropped.emit(folder, file, cell)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)
