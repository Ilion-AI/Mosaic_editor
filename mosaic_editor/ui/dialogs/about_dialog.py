# -*- coding: utf-8 -*-
"""About and hotkeys dialogs (ТЗ 4.2 Справка)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QGridLayout,
                             QGroupBox, QScrollArea, QVBoxLayout, QWidget)

from ... import config
from ...i18n import tr


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("about.title"))
        lay = QVBoxLayout(self)
        label = QLabel(tr("about.text", version=config.APP_VERSION))
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        lay.addWidget(label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.clicked.connect(lambda *_: self.accept())
        lay.addWidget(buttons)


class HotkeysDialog(QDialog):
    GROUPS = (
        ("hk.files", (
            ("Ctrl+N", "file.new"), ("Ctrl+O", "file.open"),
            ("Ctrl+S", "file.save"), ("Ctrl+Shift+S", "file.save_as"),
            ("Ctrl+I", "file.import_ref"), ("Ctrl+E", "file.export_img"),
        )),
        ("hk.edit", (
            ("Ctrl+Z", "edit.undo"), ("Ctrl+Y", "edit.redo"),
            ("Ctrl+C", "edit.copy"), ("Ctrl+V", "edit.paste"),
            ("Ctrl+X", "edit.cut"), ("Ctrl+A", "edit.select_all"),
            ("Delete", "edit.delete_sel"), ("Escape", "edit.deselect"),
        )),
        ("hk.tools", (
            ("B", "tools.brush"), ("E", "tools.eraser"),
            ("G", "tools.fill"), ("I", "tools.pipette"),
            ("S", "tools.select"), ("L", "tools.line"),
            ("M", "tools.move"),
        )),
        ("hk.nav", (
            ("Ctrl+wheel", "view.zoom_in"),
            ("Ctrl++", "view.zoom_in"), ("Ctrl+-", "view.zoom_out"),
            ("Ctrl+0", "view.zoom_100"), ("Ctrl+F", "view.fit"),
            ("Shift+wheel", "view.toolbar"),
            ("Middle mouse", "tools.move"),
        )),
        ("hk.patterns", (
            ("Arrows", "patterns.move_to"), ("Enter", "misc.apply"),
            ("Escape", "misc.cancel"),
        )),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("hk.title"))
        self.setMinimumWidth(420)
        outer = QVBoxLayout(self)
        area = QScrollArea()
        area.setWidgetResizable(True)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        for group_key, items in self.GROUPS:
            box = QGroupBox(tr(group_key))
            grid = QGridLayout(box)
            for row, (keys, name_key) in enumerate(items):
                grid.addWidget(QLabel("<b>%s</b>" % keys), row, 0)
                grid.addWidget(QLabel(tr(name_key)), row, 1)
            lay.addWidget(box)
        lay.addStretch(1)
        area.setWidget(inner)
        outer.addWidget(area)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.clicked.connect(lambda *_: self.accept())
        outer.addWidget(buttons)
