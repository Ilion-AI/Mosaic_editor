# -*- coding: utf-8 -*-
"""Grid settings dialog (ТЗ 4.2 Сетка, 5.5.1)."""
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QDoubleSpinBox,
                             QDialog, QDialogButtonBox, QFormLayout,
                             QHBoxLayout, QPushButton, QSpinBox, QVBoxLayout,
                             QWidget)

from ...i18n import tr


class ColorButton(QPushButton):
    """Button showing a color; opens QColorDialog on click."""

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.setFixedSize(60, 24)
        self._color = str(color)
        self._update()
        self.clicked.connect(self._pick)

    def _update(self):
        self.setStyleSheet("background-color: %s;" % self._color)

    def _pick(self):
        c = QColorDialog.getColor(QColor(self._color), self)
        if c.isValid():
            self._color = c.name()
            self._update()

    def color(self):
        return self._color


class GridSettingsDialog(QDialog):
    def __init__(self, grid, parent=None):
        super().__init__(parent)
        self.grid = grid
        self.setWindowTitle(tr("gs.title"))
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.chk_visible = QCheckBox()
        self.chk_visible.setChecked(grid.visible)
        form.addRow(tr("gs.visible"), self.chk_visible)

        self.btn_color = ColorButton(grid.color)
        form.addRow(tr("gs.color"), self.btn_color)

        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(0.5, 8.0)
        self.spin_thickness.setSingleStep(0.5)
        self.spin_thickness.setValue(grid.thickness)
        form.addRow(tr("gs.thickness"), self.spin_thickness)

        self.spin_opacity = QDoubleSpinBox()
        self.spin_opacity.setRange(0.0, 1.0)
        self.spin_opacity.setSingleStep(0.1)
        self.spin_opacity.setValue(grid.opacity)
        form.addRow(tr("gs.opacity"), self.spin_opacity)

        self.spin_bold_every = QSpinBox()
        self.spin_bold_every.setRange(0, 100)
        self.spin_bold_every.setValue(grid.bold_every_n)
        form.addRow(tr("gs.bold_every"), self.spin_bold_every)

        self.spin_bold_thickness = QDoubleSpinBox()
        self.spin_bold_thickness.setRange(1.0, 12.0)
        self.spin_bold_thickness.setSingleStep(0.5)
        self.spin_bold_thickness.setValue(grid.bold_thickness)
        form.addRow(tr("gs.bold_thickness"), self.spin_bold_thickness)

        self.chk_numbers = QCheckBox()
        self.chk_numbers.setChecked(grid.show_numbers)
        form.addRow(tr("gs.show_numbers"), self.chk_numbers)

        self.chk_center = QCheckBox()
        self.chk_center.setChecked(grid.show_center_lines)
        form.addRow(tr("gs.show_center"), self.chk_center)

        self.btn_center_color = ColorButton(grid.center_line_color)
        form.addRow(tr("gs.center_color"), self.btn_center_color)

        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _apply(self):
        g = self.grid
        g.visible = self.chk_visible.isChecked()
        g.color = self.btn_color.color()
        g.thickness = self.spin_thickness.value()
        g.opacity = self.spin_opacity.value()
        g.bold_every_n = self.spin_bold_every.value()
        g.bold_thickness = self.spin_bold_thickness.value()
        g.show_numbers = self.chk_numbers.isChecked()
        g.show_center_lines = self.chk_center.isChecked()
        g.center_line_color = self.btn_center_color.color()
        self.accept()
