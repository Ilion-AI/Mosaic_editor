# -*- coding: utf-8 -*-
"""Reference image layer (ТЗ 4.4.4 layer 2, 5.4)."""
from PyQt6.QtGui import QColor, QPainter


def draw_reference(painter, project, canvas_w, canvas_h, visible_rect):
    """Draw the reference image with its opacity under the cells."""
    ref = project.reference
    if ref is None or not project.reference_visible:
        return
    img = ref.qimage()
    if img is None or img.isNull():
        return
    rect = ref.target_rect(canvas_w, canvas_h)
    painter.save()
    painter.setOpacity(max(0.0, min(1.0, ref.opacity)))
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.drawImage(rect, img)
    painter.restore()
