# -*- coding: utf-8 -*-
"""Category section widget: collapsible header + pattern card grid
(ТЗ 4.6, 5.6.4)."""
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QListWidget, QListWidgetItem, QMenu,
                             QToolButton, QVBoxLayout, QWidget)

from ...i18n import tr
from .pattern_card import make_preview_icon


class PatternList(QListWidget):
    """List of pattern cards with drag & drop and context menu."""

    insert_requested = pyqtSignal(object, object)   # cat, entry
    rename_requested = pyqtSignal(object, object)
    delete_requested = pyqtSignal(object, object)
    move_requested = pyqtSignal(object, object, str)  # cat, entry, dst name

    def __init__(self, parent=None):
        super().__init__(parent)
        self._library = None
        self.setIconSize(QSize(96, 96))
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setGridSize(QSize(112, 132))
        self.setWordWrap(True)
        self.setDragEnabled(True)
        self.itemDoubleClicked.connect(
            lambda item: self.insert_requested.emit(*self._pair(item)))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)

    def set_library(self, library):
        self._library = library

    def _pair(self, item):
        return item.data(Qt.ItemDataRole.UserRole)

    def refresh(self, cat, search=""):
        self.clear()
        for entry in cat.get("patterns", []):
            if search and search.lower() not in entry["name"].lower():
                continue
            item = QListWidgetItem(
                make_preview_icon(os.path.join(self._library.root,
                                               cat["folder"],
                                               entry["preview"])),
                entry["name"])
            item.setSizeHint(QSize(108, 128))
            item.setData(Qt.ItemDataRole.UserRole, (cat, entry))
            tip = "%d x %d" % (entry.get("width", 0), entry.get("height", 0))
            item.setToolTip(entry["name"] + "\n" + tip)
            self.addItem(item)

    # drag & drop (ТЗ 5.6.3а) ------------------------------------------
    def startDrag(self, actions):
        item = self.currentItem()
        if item is None or not (actions & Qt.DropAction.CopyAction):
            super().startDrag(actions)
            return
        from PyQt6.QtCore import QMimeData
        from PyQt6.QtGui import QDrag
        cat, entry = self._pair(item)
        mime = QMimeData()
        mime.setData("application/x-mosaic-pattern",
                     ("%s|%s" % (cat["folder"], entry["file"]))
                     .encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(item.icon().pixmap(96, 96))
        drag.exec(Qt.DropAction.CopyAction)

    # context menu (ТЗ 5.6.4) ------------------------------------------
    def _context_menu(self, pos):
        item = self.itemAt(pos)
        if item is None:
            return
        cat, entry = self._pair(item)
        menu = QMenu(self)
        menu.addAction(tr("patterns.insert"),
                       lambda: self.insert_requested.emit(cat, entry))
        menu.addSeparator()
        menu.addAction(tr("patterns.rename"),
                       lambda: self.rename_requested.emit(cat, entry))
        move_menu = menu.addMenu(tr("patterns.move_to"))
        for other in self._library.categories():
            if other is cat:
                continue
            move_menu.addAction(
                other["name"],
                lambda other=other: self.move_requested.emit(cat, entry,
                                                             other["name"]))
        menu.addSeparator()
        menu.addAction(tr("patterns.delete"),
                       lambda: self.delete_requested.emit(cat, entry))
        menu.exec(self.mapToGlobal(pos))


import os  # noqa: E402  (used in refresh)


class CategorySection(QWidget):
    """One collapsible category with its pattern grid."""

    def __init__(self, cat, library, parent=None):
        super().__init__(parent)
        self.cat = cat
        self.library = library
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(2)
        self.header = QToolButton()
        self.header.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.header.setArrowType(Qt.ArrowType.DownArrow)
        self.header.setCheckable(True)
        self.header.setChecked(True)
        self.header.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.header.customContextMenuRequested.connect(self._header_menu)
        self.header.toggled.connect(self._on_toggle)
        lay.addWidget(self.header)

        self.list = PatternList()
        self.list.set_library(library)
        lay.addWidget(self.list)

        self.header.toggled.emit(True)
        self._update_title()

    def _on_toggle(self, checked):
        self.header.setArrowType(Qt.ArrowType.DownArrow if checked
                                 else Qt.ArrowType.RightArrow)
        self.list.setVisible(checked)

    def _update_title(self):
        n = len(self.cat.get("patterns", []))
        self.header.setText("%s (%d)" % (self.cat["name"], n))

    def refresh(self, search=""):
        self.list.refresh(self.cat, search)
        self._update_title()

    def _header_menu(self, pos):
        menu = QMenu(self)
        menu.addAction(tr("patterns.rename"),
                       lambda: self.window().rename_category_dialog(
                           self.cat))
        menu.addSeparator()
        menu.addAction(tr("patterns.delete"),
                       lambda: self.window().delete_category_dialog(
                           self.cat))
        menu.exec(self.header.mapToGlobal(pos))
