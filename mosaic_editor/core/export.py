# -*- coding: utf-8 -*-
"""Export of the mosaic to PNG/JPG/BMP (ТЗ 5.11)."""
import io
import os

import numpy as np
from PyQt6.QtCore import QBuffer, QIODevice, QRect, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen

from .. import config

FORMATS = {"PNG": "png", "JPG": "jpg", "BMP": "bmp"}

MAX_EXPORT_PIXELS = 64_000_000  # ~8000x8000 safety cap


class ExportOptions:
    def __init__(self, cell_px=16, grid=True, bold=True, numbers=True,
                 symbols=False, reference=False, legend=True,
                 fmt="PNG"):
        self.cell_px = int(cell_px)
        self.grid = bool(grid)
        self.bold = bool(bold)
        self.numbers = bool(numbers)
        self.symbols = bool(symbols)
        self.reference = bool(reference)
        self.legend = bool(legend)
        self.fmt = fmt


def _fmt_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024 or unit == "GB":
            return "%.1f %s" % (num_bytes, unit)
        num_bytes /= 1024.0
    return "%d B" % num_bytes


def export_resolution(project, opt):
    """(width, height) of the exported image in pixels (ТЗ 5.11.3)."""
    margins = _margins(project, opt)
    w = project.data.width * opt.cell_px + margins[0] + margins[2]
    h = project.data.height * opt.cell_px + margins[1] + margins[3]
    return w, h


def _margins(project, opt):
    left = top = right = bottom = 0
    if opt.numbers:
        left = top = opt.cell_px * 2
    if opt.legend:
        n_colors = max(1, len(project.data.used_colors()))
        cols = 6
        rows = (n_colors + cols - 1) // cols
        row_h = opt.cell_px * 2
        bottom = rows * row_h + opt.cell_px
    return left, top, right, bottom


def estimate_file_size(project, opt):
    """Estimate the resulting file size by rendering a scaled-down proxy."""
    w, h = export_resolution(project, opt)
    if w * h <= 4_000_000:
        img = render(project, opt)
        return _fmt_size(_encode(img, opt.fmt))
    # render a proxy at reduced scale and extrapolate
    k = (4_000_000 / (w * h)) ** 0.5
    proxy = ExportOptions(cell_px=max(1, int(opt.cell_px * k)),
                          grid=opt.grid, bold=opt.bold,
                          numbers=opt.numbers, symbols=opt.symbols,
                          reference=opt.reference, legend=opt.legend,
                          fmt=opt.fmt)
    pw, ph = export_resolution(project, proxy)
    img = render(project, proxy)
    size = _encode(img, opt.fmt)
    # bytes/px is roughly stable per format
    return _fmt_size(int(size * (w * h) / max(1, pw * ph)))


def _encode(img, fmt):
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, fmt)
    data = bytes(buf.data())
    buf.close()
    return len(data)


def render(project, opt):
    """Render the project to a QImage according to *opt*."""
    cell = max(1, opt.cell_px)
    W, H = export_resolution(project, opt)
    if W * H > MAX_EXPORT_PIXELS:
        raise ValueError("too_large")
    margins = _margins(project, opt)
    left, top, _right, _bottom = margins

    img = QImage(W, H, QImage.Format.Format_RGB32)
    img.fill(0xFFFFFFFF)
    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)

    ox, oy = left, top  # canvas origin inside the image

    # 1) reference image (ТЗ 5.11.2)
    if opt.reference and project.reference is not None:
        ref = project.reference.qimage()
        if ref is not None and not ref.isNull():
            rect = project.reference.target_rect(project.data.width,
                                                 project.data.height)
            target = QRect(ox + rect.x() * cell, oy + rect.y() * cell,
                           rect.width() * cell, rect.height() * cell)
            painter.setOpacity(project.reference.opacity)
            painter.drawImage(target, ref)
            painter.setOpacity(1.0)

    # 2) cells via numpy (fast bulk fill)
    arr = _cells_array(project, opt, ox, oy, W, H)
    if arr is not None:
        tmp = QImage(arr.data, arr.shape[1], arr.shape[0],
                     arr.shape[1] * 3, QImage.Format.Format_RGB888)
        painter.drawImage(0, 0, tmp)

    # 3) grid
    if opt.grid and cell >= 2:
        pen = QPen(QColor(project.grid.color))
        pen.setWidthF(project.grid.thickness)
        painter.setPen(pen)
        for x in range(project.data.width + 1):
            painter.drawLine(ox + x * cell, oy, ox + x * cell,
                             oy + project.data.height * cell)
        for y in range(project.data.height + 1):
            painter.drawLine(ox, oy + y * cell,
                             ox + project.data.width * cell, oy + y * cell)
    # 4) bold lines
    if opt.bold and project.grid.bold_every_n > 0 and cell >= 2:
        pen = QPen(QColor(project.grid.color))
        pen.setWidthF(project.grid.bold_thickness)
        painter.setPen(pen)
        n = project.grid.bold_every_n
        for x in range(0, project.data.width + 1, n):
            painter.drawLine(ox + x * cell, oy, ox + x * cell,
                             oy + project.data.height * cell)
        for y in range(0, project.data.height + 1, n):
            painter.drawLine(ox, oy + y * cell,
                             ox + project.data.width * cell, oy + y * cell)

    # 5) numbering (ТЗ 5.5.1)
    if opt.numbers and cell >= 6:
        painter.setPen(QColor("#404040"))
        font = QFont("Arial")
        font.setPixelSize(max(6, int(cell * 0.8)))
        painter.setFont(font)
        for x in range(project.data.width):
            painter.drawText(QRect(ox + x * cell, 0, cell, top - 2),
                             Qt.AlignmentFlag.AlignCenter, str(x))
        for y in range(project.data.height):
            painter.drawText(QRect(0, oy + y * cell, left - 2, cell),
                             Qt.AlignmentFlag.AlignRight
                             | Qt.AlignmentFlag.AlignVCenter, str(y))

    # 6) symbols in cells (ТЗ 5.5.2)
    if opt.symbols and cell >= 10:
        symbol_map = project.symbol_map()
        painter.setPen(QColor("#000000"))
        font = QFont("Arial")
        font.setPixelSize(max(6, int(cell * 0.6)))
        painter.setFont(font)
        for x, y, color in project.data.all_cells():
            sym = symbol_map.get(color, "?")
            painter.drawText(QRect(ox + x * cell, oy + y * cell, cell, cell),
                             Qt.AlignmentFlag.AlignCenter, sym)

    # 7) legend (ТЗ 5.11.2)
    if opt.legend:
        _draw_legend(painter, project, opt, left, top,
                     W, H, _bottom_margins(margins))

    painter.end()
    return img


def _bottom_margins(margins):
    return margins[3]


def _cells_array(project, opt, ox, oy, W, H):
    """Paint all cells into a numpy RGB array covering the whole image."""
    cell = opt.cell_px
    used = project.data.used_colors()
    if not used and (project.reference is None or not opt.reference):
        return None
    arr = np.full((H, W, 3), 255, dtype=np.uint8)
    for color in used:
        r, g, b = color
        mask = np.zeros((project.data.height, project.data.width), dtype=bool)
        coords = np.fromiter((y * project.data.width + x
                              for (x, y) in project.data.color_cells(color)),
                             dtype=np.int64)
        if coords.size == 0:
            continue
        mask.ravel()[coords] = True
        # upsample the mask to cell blocks
        blocks = np.kron(mask, np.ones((cell, cell), dtype=bool))
        ys, xs = blocks.nonzero()
        arr[ys + oy, xs + ox, 0] = r
        arr[ys + oy, xs + ox, 1] = g
        arr[ys + oy, xs + ox, 2] = b
    return arr


def _draw_legend(painter, project, opt, ox, oy, W, H, bottom):
    used = sorted(project.data.used_colors().items(),
                  key=lambda kv: -kv[1])
    if not used:
        return
    symbol_map = project.symbol_map()
    cols = 6
    rows = max(1, (len(used) + cols - 1) // cols)
    row_h = opt.cell_px * 2
    top_y = H - bottom + opt.cell_px // 2
    swatch = opt.cell_px
    font = QFont("Arial")
    font.setPixelSize(max(6, int(opt.cell_px * 0.9)))
    painter.setFont(font)
    palette = {c.rgb: c for c in project.palette.colors}
    for i, (color, count) in enumerate(used):
        row, col = divmod(i, cols)
        x = ox + col * (W - ox - 8) // cols
        y = top_y + row * row_h
        painter.fillRect(x, y, swatch, swatch, QColor(*color))
        painter.setPen(QColor("#000000"))
        info = palette.get(color)
        code = info.thread_code if info and info.thread_code else \
            "%02X%02X%02X" % color
        sym = symbol_map.get(color, "")
        label = "%s %s (%d)" % ((sym + " ") if sym else "", code, count)
        painter.drawText(x + swatch + 4, y,
                         (W - ox) // cols - swatch - 8, swatch,
                         Qt.AlignmentFlag.AlignVCenter, label)


def save_image(img, path, fmt):
    """Save QImage to path, choosing format from extension when needed."""
    ext = FORMATS.get(fmt.upper(), "png")
    if not os.path.splitext(path)[1]:
        path += "." + ext
    ok = img.save(path, fmt.upper())
    if not ok:
        raise IOError("QImage.save failed for " + path)
    return path
