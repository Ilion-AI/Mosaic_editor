# -*- coding: utf-8 -*-
"""Save-selection-as-pattern dialog (ТЗ 5.6.1)."""
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox,
                             QFormLayout, QVBoxLayout)

from ...i18n import tr


class PatternSaveDialog(QDialog):
    def __init__(self, categories, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("pt.title"))
        lay = QVBoxLayout(self)
        form = QFormLayout()

        from PyQt6.QtWidgets import QLineEdit
        self.name_edit = QLineEdit()
        form.addRow(tr("pt.name"), self.name_edit)

        self.cat_combo = QComboBox()
        self.cat_combo.setEditable(True)
        self._cats = [tr("misc.default_category")] + list(categories)
        for c in self._cats:
            self.cat_combo.addItem(c)
        form.addRow(tr("pt.category"), self.cat_combo)
        lay.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            tr("pt.save"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.name_edit.setFocus()

    def values(self):
        return (self.name_edit.text().strip() or tr("misc.untitled_pattern"),
                self.cat_combo.currentText().strip()
                or tr("misc.default_category"))
