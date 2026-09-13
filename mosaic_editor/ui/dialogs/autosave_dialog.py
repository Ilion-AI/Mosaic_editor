# -*- coding: utf-8 -*-
"""Autosave settings dialog (ТЗ 5.10)."""
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox,
                             QFormLayout, QSpinBox, QVBoxLayout)

from ...i18n import tr


class AutosaveDialog(QDialog):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("as.title"))
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.chk_enable = QCheckBox()
        self.chk_enable.setChecked(project.autosave_enabled)
        form.addRow(tr("as.enable"), self.chk_enable)

        self.spin_sec = QSpinBox()
        self.spin_sec.setRange(0, 3600)
        self.spin_sec.setValue(project.autosave_interval_sec)
        self.spin_sec.setToolTip(tr("as.by_time"))
        form.addRow(tr("as.by_time"), self.spin_sec)

        self.spin_act = QSpinBox()
        self.spin_act.setRange(0, 10000)
        self.spin_act.setValue(project.autosave_interval_act)
        self.spin_act.setToolTip(tr("as.by_actions"))
        form.addRow(tr("as.by_actions"), self.spin_act)

        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _apply(self):
        self.project.autosave_enabled = self.chk_enable.isChecked()
        self.project.autosave_interval_sec = self.spin_sec.value()
        self.project.autosave_interval_act = self.spin_act.value()
        self.project.autosave.reconfigure()
        self.project.set_modified()
        self.accept()
