# -*- coding: utf-8 -*-
"""Thread palette manager dialog (ТЗ 5.7.3)."""
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (QColorDialog, QComboBox, QDialog,
                             QDialogButtonBox, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)

from ... import config
from ...core.palette import available_libraries, load_library
from ...i18n import tr


class PaletteDialog(QDialog):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("pm.title"))
        self.setMinimumSize(560, 480)
        self._lib = None

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("pm.library")))
        self.lib_combo = QComboBox()
        for name in available_libraries():
            self.lib_combo.addItem(name.upper())
        row.addWidget(self.lib_combo)
        row.addStretch(1)
        lay.addLayout(row)

        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("pm.search"))
        self.search.textChanged.connect(self._filter)
        lay.addWidget(self.search)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["", tr("pm.library"), tr("pt.name")])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection)
        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 120)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.table)

        self.nearest_label = QLabel("")
        lay.addWidget(self.nearest_label)

        btns = QHBoxLayout()
        add_btn = QPushButton(tr("pm.add_to_project"))
        add_btn.clicked.connect(self._add_selected)
        btns.addWidget(add_btn)
        nearest_btn = QPushButton(tr("pm.find_nearest"))
        nearest_btn.clicked.connect(self._find_nearest)
        btns.addWidget(nearest_btn)
        btns.addStretch(1)
        lay.addLayout(btns)

        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        close.clicked.connect(lambda *_: self.accept())
        lay.addWidget(close)

        self.lib_combo.currentIndexChanged.connect(self._load_lib)
        self._load_lib(0)

    # ------------------------------------------------------------------
    def _load_lib(self, _idx):
        name = self.lib_combo.currentText().lower()
        self._lib = load_library(name)
        self.count_label = None
        self._fill()

    def _fill(self):
        lib = self._lib
        if lib is None:
            return
        self.table.setRowCount(len(lib.colors))
        for i, c in enumerate(lib.colors):
            pm = QPixmap(20, 20)
            pm.fill(QColor(c.r, c.g, c.b))
            self.table.setItem(i, 0, QTableWidgetItem(QIcon(pm), ""))
            self.table.setItem(i, 1, QTableWidgetItem(c.code))
            self.table.setItem(i, 2, QTableWidgetItem(c.name))
        self._filter(self.search.text())

    def _filter(self, text):
        text = (text or "").lower()
        lib = self._lib
        if lib is None:
            return
        for i, c in enumerate(lib.colors):
            visible = (not text or text in c.code.lower()
                       or text in c.name.lower())
            self.table.setRowHidden(i, not visible)

    # ------------------------------------------------------------------
    def _current_color(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._lib.colors):
            return None
        return self._lib.colors[row]

    def _add_thread(self, thread):
        if thread is None:
            return
        if self.project.palette.get(thread.rgb) is not None:
            self.project.set_current_color(thread.rgb)
            return
        if len(self.project.palette) >= self.project.palette.max_colors:
            QMessageBox.information(
                self, tr("pm.title"),
                tr("panel.palette_full", n=self.project.palette.max_colors))
            return
        self.project.palette.add(thread.rgb, thread.name, thread.code)
        self.project.palette_changed.emit()
        self.project.set_current_color(thread.rgb)
        self.nearest_label.setText(tr("pm.added", code=thread.code))

    def _add_selected(self):
        self._add_thread(self._current_color())

    def _find_nearest(self):
        color = QColorDialog.getColor(parent=self)
        if not color.isValid():
            return
        thread = self._lib.nearest((color.red(), color.green(),
                                    color.blue()))
        if thread:
            idx = self._lib.colors.index(thread)
            self.table.selectRow(idx)
            self.nearest_label.setText(tr("pm.nearest", code=thread.code,
                                          name=thread.name))
            self._add_thread(thread)
