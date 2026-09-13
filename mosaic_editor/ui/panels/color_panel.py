# -*- coding: utf-8 -*-
"""Left dock panel: current color, project palette, used colors (ТЗ 4.5)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QColorDialog, QLabel, QMessageBox, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

from ...i18n import tr
from .color_usage_widget import ColorUsageWidget
from .palette_widget import PaletteWidget


class ColorPanel(QWidget):
    """Content of the left QDockWidget."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        self.color_title = QLabel(tr("panel.current_color"))
        lay.addWidget(self.color_title)
        self.color_widget = window.color_widget
        lay.addWidget(self.color_widget)

        self.palette_title = QLabel(tr("panel.palette"))
        lay.addWidget(self.palette_title)
        self.palette_view = PaletteWidget()
        self.palette_view.color_selected.connect(window.set_current_color)
        self.palette_view.color_remove_requested.connect(
            self._remove_palette_color)
        lay.addWidget(self.palette_view, 2)

        self.add_btn = QPushButton(tr("panel.add_color"))
        self.add_btn.clicked.connect(self._add_current_color)
        lay.addWidget(self.add_btn)

        self.usage = ColorUsageWidget()
        self.usage.color_selected.connect(window.set_current_color)
        lay.addWidget(self.usage, 3)

    # ------------------------------------------------------------------
    def refresh(self):
        self.palette_view.refresh(self.window.project.palette)
        self.usage.refresh(self.window.project)
        self.usage.schedule_refresh()

    def schedule_usage_refresh(self):
        self.usage.schedule_refresh()

    # ------------------------------------------------------------------
    def _add_current_color(self):
        window = self.window
        project = window.project
        rgb, _code = project.resolve_color(project.current_color)
        if project.palette.get(rgb) is None:
            if len(project.palette) >= project.palette.max_colors:
                QMessageBox.information(
                    self, tr("panel.current_color"),
                    tr("panel.palette_full", n=project.palette.max_colors))
                return
            project.ensure_color_in_palette(rgb)
        window.set_current_color(rgb)

    def _remove_palette_color(self, rgb):
        project = self.window.project
        if project.palette.remove(rgb):
            project.palette_changed.emit()

    # ------------------------------------------------------------------
    def retranslate(self):
        self.color_title.setText(tr("panel.current_color"))
        self.palette_title.setText(tr("panel.palette"))
        self.add_btn.setText(tr("panel.add_color"))
        self.usage.retranslate()
