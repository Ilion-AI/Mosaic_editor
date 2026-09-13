# -*- coding: utf-8 -*-
"""Project palette grid widget (ТЗ 4.5)."""
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import QListWidget, QListWidgetItem, QMenu

from ...i18n import tr

ICON_SIZE = 24


def color_icon(rgb, size=ICON_SIZE):
    pm = QPixmap(size, size)
    pm.fill(QColor(*rgb))
    return QIcon(pm)


class PaletteWidget(QListWidget):
    """Grid of the project palette colors."""

    color_selected = pyqtSignal(tuple)     # set as current
    color_remove_requested = pyqtSignal(tuple)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setWrapping(True)
        self.setWordWrap(False)
        self.setGridSize(QSize(ICON_SIZE + 8, ICON_SIZE + 18))
        self.itemClicked.connect(self._on_click)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)

    def refresh(self, palette):
        self.clear()
        for c in palette.colors:
            item = QListWidgetItem(color_icon(c.rgb),
                                   "%s" % (c.thread_code or c.hex_str))
            item.setData(Qt.ItemDataRole.UserRole, c.rgb)
            tip = "%s\n%s %s" % (c.hex_str, c.thread_code or "-",
                                 c.name or "")
            item.setToolTip(tip.rstrip())
            self.addItem(item)

    def _on_click(self, item):
        rgb = item.data(Qt.ItemDataRole.UserRole)
        if rgb:
            self.color_selected.emit(tuple(rgb))

    def _context_menu(self, pos):
        item = self.itemAt(pos)
        if item is None:
            return
        rgb = tuple(item.data(Qt.ItemDataRole.UserRole))
        menu = QMenu(self)
        menu.addAction(tr("panel.set_current"), lambda:
                       self.color_selected.emit(rgb))
        menu.addAction(tr("panel.remove_color"), lambda:
                       self.color_remove_requested.emit(rgb))
        menu.exec(self.mapToGlobal(pos))
