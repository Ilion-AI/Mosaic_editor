# -*- coding: utf-8 -*-
"""Main toolbar layout (ТЗ 4.3)."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QSlider,
                             QToolBar, QToolButton, QWidget)

from ... import config
from ...i18n import tr
from .color_widget import ColorWidget

TOOL_ORDER = (config.TOOL_BRUSH, config.TOOL_ERASER, config.TOOL_FILL,
              config.TOOL_PIPETTE, config.TOOL_SELECT, config.TOOL_LINE,
              config.TOOL_MOVE)


def build_toolbar(window, actions):
    """Populate *window* toolbar from MainWindow actions + extra widgets."""
    tb = window.addToolBar("Main")
    tb.setObjectName("mainToolBar")
    tb.setMovable(False)
    tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)

    for name in ("new", "open", "save"):
        tb.addAction(actions[name])
    tb.addSeparator()
    tb.addAction(actions["undo"])
    tb.addAction(actions["redo"])
    tb.addSeparator()
    for tool in TOOL_ORDER:
        tb.addAction(actions["tool_" + tool])
    tb.addSeparator()

    # current color widget
    color_holder = QWidget()
    lay = QHBoxLayout(color_holder)
    lay.setContentsMargins(4, 0, 4, 0)
    label = QLabel(tr("toolbar.color"))
    lay.addWidget(label)
    lay.addWidget(window.color_widget)  # created in MainWindow
    tw = QToolButton()
    tw.setDefaultAction(actions["pick_color"])
    lay.addWidget(tw)
    tb.addWidget(color_holder)
    tb.addSeparator()

    # canvas size
    canvas_holder = QWidget()
    lay2 = QHBoxLayout(canvas_holder)
    lay2.setContentsMargins(4, 0, 4, 0)
    lay2.addWidget(QLabel(tr("toolbar.canvas")))
    window.canvas_size_btn = QToolButton()
    window.canvas_size_btn.setText("100 x 100")
    window.canvas_size_btn.clicked.connect(window.canvas_size_dialog)
    lay2.addWidget(window.canvas_size_btn)
    tb.addWidget(canvas_holder)
    tb.addSeparator()

    # reference opacity slider (ТЗ 4.3, 5.4.3)
    ref_holder = QWidget()
    lay3 = QHBoxLayout(ref_holder)
    lay3.setContentsMargins(4, 0, 4, 0)
    window.ref_opacity_label = QLabel(tr("toolbar.ref_opacity"))
    lay3.addWidget(window.ref_opacity_label)
    window.ref_slider = QSlider(Qt.Orientation.Horizontal)
    window.ref_slider.setRange(0, 100)
    window.ref_slider.setValue(50)
    window.ref_slider.setFixedWidth(120)
    window.ref_slider.setToolTip(tr("toolbar.ref_opacity"))
    lay3.addWidget(window.ref_slider)
    tb.addWidget(ref_holder)
    return tb


def retranslate(window):
    """Update translatable toolbar labels after a language switch."""
    window.ref_opacity_label.setText(tr("toolbar.ref_opacity"))
