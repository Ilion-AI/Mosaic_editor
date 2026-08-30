# -*- coding: utf-8 -*-
"""Status bar: coordinates, tool, zoom slider (ТЗ 4.7)."""
from PyQt6.QtWidgets import QLabel, QMainWindow, QWidget

from ...i18n import tr
from .zoom_slider import ZoomSlider


class StatusBar:
    """Wrapper managing permanent status bar widgets."""

    def __init__(self, main_window):
        self.window = main_window
        sb = main_window.statusBar()
        self.coords = QLabel(tr("status.no_cell"))
        self.coords.setMinimumWidth(170)
        self.tool = QLabel("")
        self.tool.setMinimumWidth(160)
        sb.addWidget(self.coords)
        sb.addPermanentWidget(self.tool)
        self.zoom_slider = ZoomSlider()
        sb.addPermanentWidget(self.zoom_slider)

    def set_cell(self, cell):
        if cell is None:
            self.coords.setText(tr("status.no_cell"))
        else:
            self.coords.setText(tr("status.cell", x=cell[0], y=cell[1]))

    def set_tool(self, tool_name):
        key = "tools." + tool_name
        self.tool.setText(tr("status.tool", tool=tr(key)))

    def set_message(self, text):
        self.window.statusBar().showMessage(text, 5000)

    def retranslate(self):
        self.zoom_slider.retranslate()
        self.set_tool(self.window.project.active_tool)
        self.set_cell(None)
