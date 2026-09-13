# -*- coding: utf-8 -*-
"""Canvas size dialog (ТЗ 2.2, 4.2 Сетка)."""
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel,
                             QHBoxLayout, QSpinBox, QVBoxLayout)

from ... import config
from ...i18n import tr


class CanvasSizeDialog(QDialog):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("cs.title"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        row = QHBoxLayout()
        self.w_spin = QSpinBox()
        self.w_spin.setRange(config.MIN_CANVAS_SIZE, config.MAX_CANVAS_SIZE)
        self.w_spin.setValue(project.data.width)
        self.h_spin = QSpinBox()
        self.h_spin.setRange(config.MIN_CANVAS_SIZE, config.MAX_CANVAS_SIZE)
        self.h_spin.setValue(project.data.height)
        row.addWidget(QLabel(tr("np.width")))
        row.addWidget(self.w_spin)
        row.addWidget(QLabel(tr("np.height")))
        row.addWidget(self.h_spin)
        form.addRow(tr("cs.new_size"), row)
        lay.addLayout(form)
        warn = QLabel(tr("cs.warning"))
        warn.setWordWrap(True)
        warn.setStyleSheet("color: #B26A00;")
        lay.addWidget(warn)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def values(self):
        return self.w_spin.value(), self.h_spin.value()
