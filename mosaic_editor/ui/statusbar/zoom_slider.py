# -*- coding: utf-8 -*-
"""Zoom slider for the status bar (ТЗ 4.7, 5.12.1).

The slider is logarithmic between MIN_ZOOM and MAX_ZOOM cell sizes;
100% corresponds to DEFAULT_ZOOM px per cell.
"""
import math

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QSlider, QWidget

from ... import config
from ...i18n import tr

_RANGE = 200  # slider granularity


def _px_to_slider(px):
    lo, hi = math.log(config.MIN_ZOOM), math.log(config.MAX_ZOOM)
    v = (math.log(px) - lo) / (hi - lo)
    return int(round(v * _RANGE))


def _slider_to_px(v):
    lo, hi = math.log(config.MIN_ZOOM), math.log(config.MAX_ZOOM)
    return math.exp(lo + (hi - lo) * v / _RANGE)


class ZoomSlider(QWidget):
    zoom_requested = pyqtSignal(float)   # cell size in px

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.label = QLabel(tr("status.zoom"))
        lay.addWidget(self.label)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, _RANGE)
        self.slider.setFixedWidth(140)
        self.slider.valueChanged.connect(self._on_slide)
        lay.addWidget(self.slider)
        self.percent = QLabel("100%")
        self.percent.setFixedWidth(52)
        lay.addWidget(self.percent)

    def set_cell_size(self, px):
        """Sync UI with the view (no signal loop)."""
        px = max(config.MIN_ZOOM, min(config.MAX_ZOOM, px))
        self.slider.blockSignals(True)
        self.slider.setValue(_px_to_slider(px))
        self.slider.blockSignals(False)
        self.percent.setText("%d%%" % round(px / config.DEFAULT_ZOOM * 100))

    def _on_slide(self, v):
        px = _slider_to_px(v)
        self.percent.setText("%d%%" % round(px / config.DEFAULT_ZOOM * 100))
        self.zoom_requested.emit(px)

    def retranslate(self):
        self.label.setText(tr("status.zoom"))
