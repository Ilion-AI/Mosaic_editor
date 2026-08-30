# -*- coding: utf-8 -*-
"""Grid rendering on the canvas (ТЗ 4.4.4 layers 4-7, 5.5, 7.5.1)."""
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen


def draw_grid(painter, project, view_scale, visible, canvas_w, canvas_h,
              show_numbers=True, show_center=True):
    """Draw grid lines, bold lines, center guides and numbering.

    painter: already transformed to scene coordinates (1 unit = 1 cell)
    view_scale: device pixels per scene unit (cell size on screen)
    visible: QRect of visible cells
    """
    grid = project.grid
    cell_px = view_scale

    # Grid is not drawn below the minimal cell size (ТЗ 8.4)
    if grid.visible and cell_px >= 3:
        x0 = max(0, visible.left())
        x1 = min(canvas_w, visible.right() + 1)
        y0 = max(0, visible.top())
        y1 = min(canvas_h, visible.bottom() + 1)

        # regular lines (ТЗ 5.5.1)
        color = QColor(grid.color)
        color.setAlphaF(max(0.0, min(1.0, grid.opacity)))
        pen = QPen(color)
        pen.setCosmetic(True)             # width in device pixels
        pen.setWidthF(max(1.0, grid.thickness))
        painter.setPen(pen)
        for x in range(x0, x1 + 1):
            painter.drawLine(x, y0, x, y1)
        for y in range(y0, y1 + 1):
            painter.drawLine(x0, y, x1, y)

        # bold lines every N cells
        n = max(0, int(grid.bold_every_n))
        if n > 0 and grid.bold_thickness > grid.thickness:
            pen = QPen(color)
            pen.setCosmetic(True)
            pen.setWidthF(max(1.0, grid.bold_thickness))
            painter.setPen(pen)
            bx0 = (x0 // n) * n
            for x in range(bx0, x1 + 1, n):
                painter.drawLine(x, y0, x, y1)
            by0 = (y0 // n) * n
            for y in range(by0, y1 + 1, n):
                painter.drawLine(x0, y, x1, y)

    # center guides (ТЗ 5.5.1)
    if show_center and grid.show_center_lines and cell_px >= 3:
        pen = QPen(QColor(grid.center_line_color))
        pen.setCosmetic(True)
        pen.setWidthF(1.5)
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        cx = canvas_w // 2
        cy = canvas_h // 2
        painter.drawLine(cx, 0, cx, canvas_h)
        painter.drawLine(0, cy, canvas_w, cy)

    # numbering (ТЗ 5.5.1)
    if show_numbers and grid.show_numbers and cell_px >= 8:
        font = QFont("Arial")
        font.setPixelSize(max(7, min(14, int(cell_px * 0.45))))
        painter.setFont(font)
        painter.setPen(QColor("#404040"))
        x0 = max(0, visible.left())
        x1 = min(canvas_w - 1, visible.right())
        y0 = max(0, visible.top())
        y1 = min(canvas_h - 1, visible.bottom())
        step = 1
        while cell_px * step < 26:   # thin out labels when zoomed out
            step += 1
        for x in range(x0 - x0 % step, x1 + 1, step):
            painter.save()
            painter.translate(x + 0.5, -0.35)
            painter.scale(1.0 / view_scale, 1.0 / view_scale)
            painter.drawText(QRect(-40, -14, 80, 14),
                             Qt.AlignmentFlag.AlignCenter, str(x))
            painter.restore()
        for y in range(y0 - y0 % step, y1 + 1, step):
            painter.save()
            painter.translate(-0.35, y + 0.5)
            painter.scale(1.0 / view_scale, 1.0 / view_scale)
            painter.drawText(QRect(-40, -7, 40, 14),
                             Qt.AlignmentFlag.AlignRight
                             | Qt.AlignmentFlag.AlignVCenter, str(y))
            painter.restore()
