# -*- coding: utf-8 -*-
"""Color picker widget: swatch + R/G/B + HEX (ТЗ 4.3, 5.2.2)."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QColorDialog, QGridLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QSizePolicy,
                             QSpinBox, QVBoxLayout, QWidget)

from ...i18n import tr


class ColorWidget(QWidget):
    """Current color editor shared by the toolbar and the color panel."""

    color_changed = pyqtSignal(tuple)

    def __init__(self, compact=False, parent=None):
        super().__init__(parent)
        self._updating = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)

        self.swatch = QPushButton()
        self.swatch.setFixedSize(34, 34)
        self.swatch.setSizePolicy(QSizePolicy.Policy.Fixed,
                                  QSizePolicy.Policy.Fixed)
        self.swatch.clicked.connect(self._pick_color)
        layout.addWidget(self.swatch)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(2)

        def spin(value):
            sb = QSpinBox()
            sb.setRange(0, 255)
            sb.setValue(value)
            sb.setToolTip(tr("toolbar.rgb_hint"))
            sb.valueChanged.connect(self._spin_changed)
            return sb

        self.r_spin = spin(0)
        self.g_spin = spin(0)
        self.b_spin = spin(0)
        grid.addWidget(QLabel("R:"), 0, 0)
        grid.addWidget(self.r_spin, 0, 1)
        grid.addWidget(QLabel("G:"), 1, 0)
        grid.addWidget(self.g_spin, 1, 1)
        grid.addWidget(QLabel("B:"), 2, 0)
        grid.addWidget(self.b_spin, 2, 1)
        layout.addLayout(grid)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.hex_edit = QLineEdit("#000000")
        self.hex_edit.setInputMask("#HHHHHH")
        self.hex_edit.setFixedWidth(90)
        self.hex_edit.setToolTip(tr("toolbar.hex_hint"))
        self.hex_edit.editingFinished.connect(self._hex_changed)
        col.addWidget(self.hex_edit)
        self.pick_btn = QPushButton(tr("panel.pick_color"))
        self.pick_btn.clicked.connect(self._pick_color)
        col.addWidget(self.pick_btn)
        layout.addLayout(col)

        self.set_color((0, 0, 0))

    # ------------------------------------------------------------------
    def set_color(self, rgb):
        """Programmatic update (no signal)."""
        rgb = tuple(max(0, min(255, int(v))) for v in rgb)
        self._updating = True
        try:
            self.r_spin.setValue(rgb[0])
            self.g_spin.setValue(rgb[1])
            self.b_spin.setValue(rgb[2])
            self.hex_edit.setText("#%02X%02X%02X" % rgb)
            self.swatch.setStyleSheet(
                "background-color: %s; border: 1px solid #777;" % (
                    "#%02X%02X%02X" % rgb))
        finally:
            self._updating = False
        self._rgb = rgb

    def color(self):
        return self._rgb

    # ------------------------------------------------------------------
    def _commit(self, rgb):
        """Update UI from a user edit and notify listeners once."""
        self.set_color(rgb)
        self.color_changed.emit(self._rgb)

    def _spin_changed(self, _value):
        if self._updating:
            return
        self._commit((self.r_spin.value(), self.g_spin.value(),
                      self.b_spin.value()))

    def _hex_changed(self):
        if self._updating:
            return
        text = self.hex_edit.text().strip().lstrip("#")
        try:
            if len(text) == 6:
                rgb = (int(text[0:2], 16), int(text[2:4], 16),
                       int(text[4:6], 16))
            elif len(text) == 3:
                rgb = tuple(int(c * 2, 16) for c in text)
            else:
                return
        except ValueError:
            return
        self._commit(rgb)

    def _pick_color(self):
        color = QColorDialog.getColor(QColor(*self._rgb), self,
                                      tr("panel.pick_color"))
        if color.isValid():
            self._commit((color.red(), color.green(), color.blue()))
