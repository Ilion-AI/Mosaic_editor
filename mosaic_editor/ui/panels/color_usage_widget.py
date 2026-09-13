# -*- coding: utf-8 -*-
"""Used-colors list with per-color counters (ТЗ 5.8)."""
from PyQt6.QtCore import QSize, Qt, pyqtSignal, QTimer
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QVBoxLayout, QWidget)

from ...i18n import tr
from .palette_widget import color_icon


class ColorUsageWidget(QWidget):
    """Real-time list: swatch + hex/code + number of cells."""

    color_selected = pyqtSignal(tuple)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.title = QLabel(tr("panel.used_colors"))
        lay.addWidget(self.title)
        self.list = QListWidget()
        self.list.setIconSize(QSize(18, 18))
        self.list.itemClicked.connect(self._on_click)
        lay.addWidget(self.list)
        self.total_label = QLabel("0")
        lay.addWidget(self.total_label)
        self._dirty = False
        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    # ------------------------------------------------------------------
    def schedule_refresh(self):
        self._dirty = True

    def _on_tick(self):
        if self._dirty:
            self._dirty = False
            self.refresh(self._project)

    def refresh(self, project):
        self._project = project
        used = project.data.used_colors()
        palette = {c.rgb: c for c in project.palette.colors}
        self.list.clear()
        for color, count in sorted(used.items(), key=lambda kv: -kv[1]):
            info = palette.get(color)
            code = info.thread_code if info and info.thread_code else \
                "#%02X%02X%02X" % color
            label = "%s  %s" % (code, count)
            item = QListWidgetItem(color_icon(color, 18), label)
            item.setData(Qt.ItemDataRole.UserRole, tuple(color))
            item.setToolTip("%s %s" % (info.name, info.hex_str)
                            if info else "#%02X%02X%02X" % color)
            self.list.addItem(item)
        self.total_label.setText(tr("panel.total", n=project.data.total_cells()))

    def retranslate(self):
        self.title.setText(tr("panel.used_colors"))

    def _on_click(self, item):
        rgb = item.data(Qt.ItemDataRole.UserRole)
        if rgb:
            self.color_selected.emit(tuple(rgb))
