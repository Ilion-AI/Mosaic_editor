# -*- coding: utf-8 -*-
"""Export image dialog (ТЗ 5.11)."""
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog,
                             QDialogButtonBox, QFileDialog, QFormLayout,
                             QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QSpinBox, QVBoxLayout)

from ... import config
from ...core.export import FORMATS, estimate_file_size, export_resolution
from ...i18n import tr


class ExportDialog(QDialog):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("exp.title"))
        self.setMinimumWidth(460)

        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.fmt_combo = QComboBox()
        for name in FORMATS:
            self.fmt_combo.addItem(name)
        form.addRow(tr("exp.format"), self.fmt_combo)

        self.cell_spin = QSpinBox()
        self.cell_spin.setRange(1, 100)
        self.cell_spin.setValue(16)
        form.addRow(tr("exp.cell_px"), self.cell_spin)

        opts = QGroupBox(tr("exp.title"))
        obox = QFormLayout(opts)
        self.chk_grid = QCheckBox(tr("exp.opt_grid"))
        self.chk_grid.setChecked(True)
        self.chk_bold = QCheckBox(tr("exp.opt_bold"))
        self.chk_bold.setChecked(True)
        self.chk_numbers = QCheckBox(tr("exp.opt_numbers"))
        self.chk_numbers.setChecked(True)
        self.chk_symbols = QCheckBox(tr("exp.opt_symbols"))
        self.chk_ref = QCheckBox(tr("exp.opt_ref"))
        self.chk_legend = QCheckBox(tr("exp.opt_legend"))
        self.chk_legend.setChecked(True)
        for wdg in (self.chk_grid, self.chk_bold, self.chk_numbers,
                    self.chk_symbols, self.chk_ref, self.chk_legend):
            obox.addRow(wdg)
        form.addRow(opts)
        lay.addLayout(form)

        self.info = QLabel("")
        lay.addWidget(self.info)
        self._path = ""
        prow = QHBoxLayout()
        self.path_edit = QLineEdit()
        prow.addWidget(self.path_edit)
        browse = QPushButton(tr("np.browse"))
        browse.clicked.connect(self._browse)
        prow.addWidget(browse)
        form2 = QFormLayout()
        form2.addRow(tr("exp.file_path"), prow)
        lay.addLayout(form2)

        self.cell_spin.valueChanged.connect(self._update_info)
        for cb in (self.chk_grid, self.chk_bold, self.chk_numbers,
                   self.chk_symbols, self.chk_ref, self.chk_legend):
            cb.toggled.connect(self._update_info)
        self.fmt_combo.currentIndexChanged.connect(self._update_info)
        self._update_info()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            tr("exp.export"))
        buttons.accepted.connect(self._do_export)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    # ------------------------------------------------------------------
    def options(self):
        from ...core.export import ExportOptions
        return ExportOptions(
            cell_px=self.cell_spin.value(),
            grid=self.chk_grid.isChecked(),
            bold=self.chk_bold.isChecked(),
            numbers=self.chk_numbers.isChecked(),
            symbols=self.chk_symbols.isChecked(),
            reference=self.chk_ref.isChecked(),
            legend=self.chk_legend.isChecked(),
            fmt=self.fmt_combo.currentText(),
        )

    def _update_info(self):
        try:
            w, h = export_resolution(self.project, self.options())
            size = estimate_file_size(self.project, self.options())
            self.info.setText("%s    %s" % (tr("exp.resolution", w=w, h=h),
                                            tr("exp.file_size", size=size)))
        except Exception:
            self.info.setText(tr("exp.too_large"))

    def _browse(self):
        fmt = self.fmt_combo.currentText().lower()
        path, _ = QFileDialog.getSaveFileName(
            self, tr("exp.title"), "mosaic." + fmt,
            ";;".join("%s (*.%s)" % (k.lower(), v)
                      for k, v in FORMATS.items()))
        if path:
            self._path = path
            self.path_edit.setText(path)

    def _do_export(self):
        if not self.path_edit.text().strip():
            self._browse()
            if not self.path_edit.text().strip():
                return
        self.accept()

    def export_path(self):
        return self.path_edit.text().strip()
