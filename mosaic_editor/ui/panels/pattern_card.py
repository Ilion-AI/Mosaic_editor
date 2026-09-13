# -*- coding: utf-8 -*-
"""Pattern card: preview + name in the library lists (ТЗ 4.6, 5.6.4)."""
import os

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap


def make_preview_icon(path, size=96):
    """QIcon from a preview PNG; gray placeholder when missing."""
    if path and os.path.exists(path):
        return QIcon(path)
    pm = QPixmap(size, size)
    pm.fill(QColor("#E0E0E0"))
    return QIcon(pm)


def pattern_tooltip(pattern):
    return "%s\n%d x %d, %d cells" % (pattern.name, pattern.width,
                                      pattern.height, pattern.cell_count)


class PatternCard:
    """Helper binding a library index entry to a QListWidgetItem."""

    def __init__(self, item, cat, entry):
        self.item = item
        self.cat = cat
        self.entry = entry
