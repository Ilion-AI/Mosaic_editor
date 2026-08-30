# -*- coding: utf-8 -*-
"""Pattern library panel: categories, search, DnD source (ТЗ 4.6, 5.6)."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QPushButton, QScrollArea, QToolButton,
                             QVBoxLayout, QWidget)

from ...i18n import tr
from .category_tree import CategorySection


class PatternLibraryPanel(QWidget):
    """Content of the right QDockWidget."""

    insert_requested = pyqtSignal(object, object)  # cat, entry

    def __init__(self, library, parent=None):
        super().__init__(parent)
        self.library = library
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        self.title = QLabel(tr("patterns.library"))
        self.title.setStyleSheet("font-weight: bold;")
        lay.addWidget(self.title)

        row = QHBoxLayout()
        self.new_cat_btn = QPushButton(tr("patterns.new_category"))
        self.new_cat_btn.clicked.connect(self._new_category)
        row.addWidget(self.new_cat_btn)
        row.addStretch(1)
        lay.addLayout(row)

        srow = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("patterns.search"))
        self.search.textChanged.connect(self.refresh)
        srow.addWidget(self.search)
        lay.addLayout(srow)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.container = QWidget()
        self.container_lay = QVBoxLayout(self.container)
        self.container_lay.setContentsMargins(0, 0, 0, 0)
        self.container_lay.setSpacing(4)
        self.container_lay.addStretch(1)
        self.scroll.setWidget(self.container)
        lay.addWidget(self.scroll, 1)

        self.empty_label = QLabel(tr("patterns.empty"))
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: gray;")
        lay.addWidget(self.empty_label)

    # ------------------------------------------------------------------
    def sections(self):
        out = []
        for i in range(self.container_lay.count()):
            w = self.container_lay.itemAt(i).widget()
            if isinstance(w, CategorySection):
                out.append(w)
        return out

    def refresh(self, search=None):
        if search is None:
            search = self.search.text()
        for section in self.sections():
            self.container_lay.removeWidget(section)
            section.deleteLater()
        for cat in self.library.categories():
            section = CategorySection(cat, self.library)
            section.list.insert_requested.connect(self.insert_requested)
            section.list.rename_requested.connect(
                lambda cat, entry: self.window().rename_pattern_dialog(
                    cat, entry))
            section.list.delete_requested.connect(
                lambda cat, entry: self.window().delete_pattern_dialog(
                    cat, entry))
            section.list.move_requested.connect(self._move_pattern)
            self.container_lay.insertWidget(self.container_lay.count() - 1,
                                            section)
            section.refresh(search or "")
        has_any = any(cat.get("patterns") for cat in
                      self.library.categories())
        self.empty_label.setVisible(not has_any)

    def _move_pattern(self, cat, entry, dst_name):
        dst = self.library.category_by_name(dst_name)
        if dst:
            self.library.move_pattern(cat, entry, dst)
            self.refresh()

    def _new_category(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, tr("patterns.new_category"),
                                        tr("patterns.category_name"))
        if ok and name.strip():
            self.library.create_category(name.strip())
            self.refresh()

    def retranslate(self):
        self.title.setText(tr("patterns.library"))
        self.new_cat_btn.setText(tr("patterns.new_category"))
        self.search.setPlaceholderText(tr("patterns.search"))
        self.empty_label.setText(tr("patterns.empty"))
