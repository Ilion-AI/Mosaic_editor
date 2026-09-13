# -*- coding: utf-8 -*-
"""New project dialog (ТЗ 5.1.1)."""
import os

from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog,
                             QDialogButtonBox, QDoubleSpinBox, QFileDialog,
                             QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QSpinBox,
                             QVBoxLayout)

from ... import config
from ...i18n import tr


class NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("np.title"))
        self.setMinimumWidth(440)
        self._image_warning_shown = False

        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        self.name_edit = QLineEdit(config.DEFAULT_PROJECT_NAME)
        form.addRow(tr("np.name"), self.name_edit)

        # canvas size group
        size_box = QGroupBox(tr("np.canvas_size"))
        sform = QFormLayout(size_box)
        row = QHBoxLayout()
        self.w_spin = QSpinBox()
        self.w_spin.setRange(config.MIN_CANVAS_SIZE, config.MAX_CANVAS_SIZE)
        self.w_spin.setValue(config.DEFAULT_CANVAS_W)
        self.h_spin = QSpinBox()
        self.h_spin.setRange(config.MIN_CANVAS_SIZE, config.MAX_CANVAS_SIZE)
        self.h_spin.setValue(config.DEFAULT_CANVAS_H)
        row.addWidget(QLabel(tr("np.width")))
        row.addWidget(self.w_spin)
        row.addWidget(QLabel(tr("np.height")))
        row.addWidget(self.h_spin)
        row.addStretch(1)
        sform.addRow(row)
        self.from_image_check = QCheckBox(tr("np.from_image"))
        sform.addRow(self.from_image_check)
        scale_row = QHBoxLayout()
        scale_row.addWidget(QLabel(tr("np.image_scale")))
        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.1, 8.0)
        self.scale_spin.setSingleStep(0.5)
        self.scale_spin.setValue(1.0)
        scale_row.addWidget(self.scale_spin)
        scale_row.addStretch(1)
        sform.addRow(scale_row)
        form.addRow(size_box)

        # palette
        self.max_colors_spin = QSpinBox()
        self.max_colors_spin.setRange(1, 500)
        self.max_colors_spin.setValue(config.DEFAULT_MAX_COLORS)
        form.addRow(tr("np.max_colors"), self.max_colors_spin)

        self.mode_combo = QComboBox()
        self._modes = [
            (config.PALETTE_MODE_FREE, tr("np.palette_free")),
            (config.PALETTE_MODE_DMC, tr("np.palette_dmc")),
            (config.PALETTE_MODE_ANCHOR, tr("np.palette_anchor")),
            (config.PALETTE_MODE_GAMMA, tr("np.palette_gamma")),
            (config.PALETTE_MODE_COMBO, tr("np.palette_combo")),
        ]
        for _mode, label in self._modes:
            self.mode_combo.addItem(label)
        form.addRow(tr("np.palette_mode"), self.mode_combo)
        lay.addLayout(form)

        # reference image
        ref_box = QGroupBox(tr("np.reference"))
        rform = QFormLayout(ref_box)
        rrow = QHBoxLayout()
        self.ref_edit = QLineEdit()
        rrow.addWidget(self.ref_edit)
        browse = QPushButton(tr("np.browse"))
        browse.clicked.connect(self._browse)
        rrow.addWidget(browse)
        rform.addRow(rrow)
        self.ref_scale_combo = QComboBox()
        self._ref_modes = [
            (config.REF_SCALE_ONE_TO_ONE, tr("ir.one_to_one")),
            (config.REF_SCALE_FIT, tr("ir.fit")),
            (config.REF_SCALE_STRETCH, tr("ir.stretch")),
        ]
        for _m, label in self._ref_modes:
            self.ref_scale_combo.addItem(label)
        rform.addRow(tr("np.ref_scale"), self.ref_scale_combo)
        lay.addWidget(ref_box)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            tr("np.create"))
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("np.reference"), "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if path:
            self.ref_edit.setText(path)
            self._image_warning_shown = False

    def _validate(self):
        self.from_image = self.from_image_check.isChecked()
        if self.from_image:
            path = self.ref_edit.text().strip()
            if not path or not os.path.exists(path):
                QMessageBox.warning(self, tr("np.title"),
                                    tr("np.invalid_path"))
                return
        self.accept()

    # -- results ---------------------------------------------------------
    def values(self):
        mode = self._modes[self.mode_combo.currentIndex()][0]
        ref_mode = self._ref_modes[self.ref_scale_combo.currentIndex()][0]
        return {
            "name": self.name_edit.text().strip() or
                    tr("app.untitled"),
            "from_image": self.from_image_check.isChecked(),
            "width": self.w_spin.value(),
            "height": self.h_spin.value(),
            "scale": self.scale_spin.value(),
            "max_colors": self.max_colors_spin.value(),
            "palette_mode": mode,
            "ref_path": self.ref_edit.text().strip(),
            "ref_scale": ref_mode,
        }
