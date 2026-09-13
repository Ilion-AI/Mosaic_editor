# -*- coding: utf-8 -*-
"""Reference import dialog (ТЗ 5.4)."""
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox,
                             QDoubleSpinBox, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QVBoxLayout)

from ... import config
from ...i18n import tr


class ReferenceDialog(QDialog):
    """Choose a file, placement mode and opacity for the reference."""

    def __init__(self, path="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ir.title"))
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        form = QFormLayout()

        prow = QHBoxLayout()
        self.path_edit = QLineEdit(path)
        prow.addWidget(self.path_edit)
        browse = QPushButton(tr("np.browse"))
        browse.clicked.connect(self._browse)
        prow.addWidget(browse)
        form.addRow(tr("np.reference"), prow)

        self.mode_combo = QComboBox()
        self._modes = [
            (config.REF_SCALE_ONE_TO_ONE, tr("ir.one_to_one")),
            (config.REF_SCALE_FIT, tr("ir.fit")),
            (config.REF_SCALE_STRETCH, tr("ir.stretch")),
        ]
        for _m, label in self._modes:
            self.mode_combo.addItem(label)
        form.addRow(tr("ir.scale_mode"), self.mode_combo)

        self.opacity_spin = QDoubleSpinBox()
        self.opacity_spin.setRange(0.05, 1.0)
        self.opacity_spin.setSingleStep(0.1)
        self.opacity_spin.setValue(0.5)
        form.addRow(tr("ir.opacity"), self.opacity_spin)
        lay.addLayout(form)

        self.remove_btn = None
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _browse(self):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, tr("ir.title"), "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if path:
            self.path_edit.setText(path)

    def values(self):
        mode = self._modes[self.mode_combo.currentIndex()][0]
        return self.path_edit.text().strip(), mode, self.opacity_spin.value()
