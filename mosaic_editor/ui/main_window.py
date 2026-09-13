# -*- coding: utf-8 -*-
"""MainWindow -- application orchestration (ТЗ 4, 7.2)."""
import os
import platform

from PyQt6.QtCore import QPoint, QRect, QSettings, Qt, QTimer
from PyQt6.QtGui import (QAction, QColor, QGuiApplication, QIcon, QImage,
                         QKeySequence)
from PyQt6.QtWidgets import (QApplication, QColorDialog, QDockWidget,
                             QFileDialog, QInputDialog, QMainWindow, QMenu,
                             QMessageBox)

from .. import config
from ..core.commands.cell_commands import (CanvasResizeCommand,
                                           CellsChangeCommand, PasteCommand)
from ..core.export import render as export_render
from ..core.export import save_image
from ..core.pattern import Pattern, PatternLibraryManager
from ..core.project import Project, ReferenceImage
from ..core.tools import create_tools
from ..i18n import instance as i18n_instance
from ..i18n import set_language, tr
from .canvas.mosaic_scene import MosaicScene
from .canvas.mosaic_view import MosaicView
from .dialogs.about_dialog import AboutDialog, HotkeysDialog
from .dialogs.autosave_dialog import AutosaveDialog
from .dialogs.canvas_size_dialog import CanvasSizeDialog
from .dialogs.export_dialog import ExportDialog
from .dialogs.grid_settings_dialog import GridSettingsDialog
from .dialogs.new_project_dialog import NewProjectDialog
from .dialogs.palette_dialog import PaletteDialog
from .dialogs.pattern_save_dialog import PatternSaveDialog
from .dialogs.reference_dialog import ReferenceDialog
from .menu_bar import build_menu_bar
from .panels.color_panel import ColorPanel
from .panels.pattern_library import PatternLibraryPanel
from .statusbar.status_bar import StatusBar
from .toolbar.main_toolbar import build_toolbar, retranslate as tb_retranslate

SETTINGS_ORG = config.ORG_NAME
SETTINGS_APP = config.APP_ID


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = Project()
        self.settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        self.library = PatternLibraryManager()

        self.clipboard_cells = None     # dict (dx,dy) -> color
        self.clipboard_size = (0, 0)
        self.paste = None               # active paste state (dict)

        self.actions = {}
        self._build_actions()

        # shared color widget (toolbar + color panel)
        from .toolbar.color_widget import ColorWidget
        self.color_widget = ColorWidget()

        # canvas ----------------------------------------------------------
        self.scene = MosaicScene(self.project, self)
        self.view = MosaicView(self.scene, self)
        self.setCentralWidget(self.view)

        # panels -----------------------------------------------------------
        self.color_dock = QDockWidget(tr("panel.current_color"), self)
        self.color_dock.setObjectName("colorDock")
        self.color_panel = ColorPanel(self)
        self.color_dock.setWidget(self.color_panel)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,
                           self.color_dock)

        self.patterns_dock = QDockWidget(tr("patterns.library"), self)
        self.patterns_dock.setObjectName("patternsDock")
        self.pattern_panel = PatternLibraryPanel(self.library)
        self.pattern_panel.insert_requested.connect(
            lambda cat, entry: self.insert_pattern(cat, entry))
        self.patterns_dock.setWidget(self.pattern_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,
                           self.patterns_dock)

        # toolbar / statusbar ------------------------------------------------
        self.toolbar = build_toolbar(self, self.actions)
        self.status = StatusBar(self)
        self.status.set_tool(self.project.active_tool)

        # tools ------------------------------------------------------------
        self.tools = create_tools(_ToolContext(self))
        self._set_tool(self.project.active_tool)

        # wiring -------------------------------------------------------------
        self._connect()
        build_menu_bar(self)
        self._restore_ui_state()
        self._update_title()
        self._update_canvas_button()
        self.color_panel.refresh()
        self.pattern_panel.refresh()
        self.update_undo_actions()
        QTimer.singleShot(200, self._recover_autosaves)

    # ==================================================================
    # Actions (ТЗ 4.2, 6)
    # ==================================================================
    def _icon(self, name):
        path = os.path.join(config.icons_dir(), name + ".png")
        return QIcon(path) if os.path.exists(path) else QIcon()

    def _act(self, key, text_key, shortcut=None, icon=None,
             checkable=False, tip_key=None):
        act = QAction(self._icon(icon or key), tr(text_key), self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.setCheckable(checkable)
        act.setObjectName(key)
        self.actions[key] = act
        self.actions[key + ":key"] = text_key
        return act

    def _build_actions(self):
        a = self._act
        a("new", "file.new", "Ctrl+N", "new")
        a("open", "file.open", "Ctrl+O", "open")
        a("save", "file.save", "Ctrl+S", "save")
        a("save_as", "file.save_as", "Ctrl+Shift+S", "save")
        a("import_ref", "file.import_ref", "Ctrl+I", "open")
        a("export_img", "file.export_img", "Ctrl+E", "save")
        a("exit", "file.exit", "Alt+F4")

        a("undo", "edit.undo", "Ctrl+Z", "undo")
        a("redo", "edit.redo", "Ctrl+Y", "redo")
        a("cut", "edit.cut", "Ctrl+X")
        a("copy", "edit.copy", "Ctrl+C")
        a("paste", "edit.paste", "Ctrl+V")
        a("delete_sel", "edit.delete_sel", "Delete")
        a("select_all", "edit.select_all", "Ctrl+A")
        a("deselect", "edit.deselect", "Escape")

        a("zoom_in", "view.zoom_in", "Ctrl++")
        a("zoom_out", "view.zoom_out", "Ctrl+-")
        a("zoom_100", "view.zoom_100", "Ctrl+0")
        a("fit", "view.fit", "Ctrl+F")
        a("show_grid", "view.show_grid", None, checkable=True)
        a("show_ref", "view.show_ref", None, checkable=True)
        a("show_numbers", "view.show_numbers", None, checkable=True)
        a("show_center", "view.show_center", None, checkable=True)
        a("show_symbols", "grid.symbols", None, checkable=True)
        a("toggle_toolbar", "view.toolbar", None, checkable=True)

        a("grid_settings", "grid.settings")
        a("canvas_size", "grid.canvas_size")

        hotkeys = {"brush": "B", "eraser": "E", "fill": "G",
                   "pipette": "I", "select": "S", "line": "L",
                   "move": "M"}
        for tool in config.ACTIVE_TOOLS:
            act = a("tool_" + tool, "tools." + tool, hotkeys[tool],
                    icon=tool, checkable=True)
            act.toggled.connect(
                lambda checked, t=tool: checked and self._set_tool(t))
            act.setToolTip(tr("hint." + tool))

        a("save_pattern", "patterns.save_sel")
        a("manage_library", "patterns.manage")
        a("import_pattern", "patterns.import")

        a("autosave_settings", "settings.autosave")
        a("palette_mgr", "settings.palette_mgr")
        a("hotkeys", "settings.hotkeys")
        a("about", "help.about")

        a("pick_color", "misc.color", None, "pick")
        # default checks
        self.actions["show_grid"].setChecked(True)
        self.actions["show_ref"].setChecked(True)
        self.actions["show_numbers"].setChecked(True)
        self.actions["show_center"].setChecked(True)
        self.actions["toggle_toolbar"].setChecked(True)
        self.actions["tool_" + config.TOOL_BRUSH].setChecked(True)

    # ==================================================================
    # Wiring
    # ==================================================================
    def _connect(self):
        act = self.actions
        p = self.project
        v = self.view
        act["new"].triggered.connect(self.new_project)
        act["open"].triggered.connect(self.open_project)
        act["save"].triggered.connect(self.save_project)
        act["save_as"].triggered.connect(self.save_project_as)
        act["import_ref"].triggered.connect(self.import_reference)
        act["export_img"].triggered.connect(self.export_image)
        act["exit"].triggered.connect(self.close)

        act["undo"].triggered.connect(self.undo)
        act["redo"].triggered.connect(self.redo)
        act["cut"].triggered.connect(self.cut_selection)
        act["copy"].triggered.connect(self.copy_selection)
        act["paste"].triggered.connect(self.paste_clipboard)
        act["delete_sel"].triggered.connect(self.delete_selection)
        act["select_all"].triggered.connect(self.select_all)
        act["deselect"].triggered.connect(self.deselect)

        act["zoom_in"].triggered.connect(v.zoom_in)
        act["zoom_out"].triggered.connect(v.zoom_out)
        act["zoom_100"].triggered.connect(v.zoom_reset)
        act["fit"].triggered.connect(v.fit_canvas)
        act["show_grid"].toggled.connect(
            lambda c: (setattr(p.grid, "visible", c), self._grid_toggled()))
        act["show_numbers"].toggled.connect(
            lambda c: (setattr(p.grid, "show_numbers", c),
                       self._grid_toggled()))
        act["show_center"].toggled.connect(
            lambda c: (setattr(p.grid, "show_center_lines", c),
                       self._grid_toggled()))
        act["show_ref"].toggled.connect(
            lambda c: (setattr(p, "reference_visible", c),
                       self.scene.update()))
        act["show_symbols"].toggled.connect(
            lambda c: (setattr(p.grid, "show_symbols", c),
                       self._grid_toggled()))
        act["toggle_toolbar"].toggled.connect(
            lambda c: self.toolbar.setVisible(c))

        act["grid_settings"].triggered.connect(self.grid_settings_dialog)
        act["canvas_size"].triggered.connect(self.canvas_size_dialog)
        act["save_pattern"].triggered.connect(self.save_selection_pattern)
        act["manage_library"].triggered.connect(self.manage_library)
        act["import_pattern"].triggered.connect(self.import_pattern)
        act["autosave_settings"].triggered.connect(
            lambda: AutosaveDialog(p, self).exec())
        act["palette_mgr"].triggered.connect(
            lambda: PaletteDialog(p, self).exec())
        act["hotkeys"].triggered.connect(
            lambda: HotkeysDialog(self).exec())
        act["about"].triggered.connect(lambda: AboutDialog(self).exec())
        act["pick_color"].triggered.connect(self.pick_color_dialog)

        # color widget
        self.color_widget_color = self.color_panel.color_widget
        self.color_widget_color.color_changed.connect(
            lambda rgb: self.set_current_color(rgb, from_widget=True))
        act_pick = self.actions["pick_color"]
        # view -> tools / status
        v.cell_pressed.connect(self._cell_pressed)
        v.cell_moved.connect(self._cell_moved)
        v.cell_released.connect(self._cell_released)
        v.cell_hover.connect(lambda cell: self.status.set_cell(cell))
        v.zoom_changed.connect(self.status.zoom_slider.set_cell_size)
        self.status.zoom_slider.zoom_requested.connect(
            lambda px: v.set_zoom(px))
        v.paste_arrow.connect(lambda dx, dy: self.move_paste(dx, dy))
        v.paste_apply.connect(self.apply_paste)
        v.paste_cancel.connect(self.cancel_paste)
        v.pattern_dropped.connect(self.pattern_dropped)
        v.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        v.customContextMenuRequested.connect(self._context_menu)

        # project signals
        p.data.cells_changed.connect(self._cells_changed)
        p.canvas_changed.connect(self.scene.set_canvas_size)
        p.canvas_changed.connect(
            lambda w, h: self._update_canvas_button())
        p.palette_changed.connect(self.color_panel.refresh)
        p.grid_changed.connect(self._grid_toggled)
        p.reference_changed.connect(self.scene.update)
        p.color_changed.connect(self._color_changed)
        p.modified_changed.connect(lambda _m: self._update_title())
        p.file_changed.connect(lambda _p: self._update_title())
        p.status_message.connect(lambda msg: self.status.set_message(msg))
        p.history.changed.connect(self.update_undo_actions)
        p.autosave.saved.connect(
            lambda path: self.status.set_message(
                tr("status.autosaved",
                   time=QTime_Now())))
        self.scene.selection_overlay  # noqa: B018 - ensure created
        i18n_instance().language_changed.connect(lambda _l:
                                                 self.retranslate())

        self.ref_slider.valueChanged.connect(self._ref_opacity_changed)

    # ==================================================================
    # Tools / context
    # ==================================================================
    def _set_tool(self, name):
        if not hasattr(self, "tools"):
            return
        old = getattr(self, "_active_tool_obj", None)
        if old is not None:
            old.deactivated()
        self.project.active_tool = name
        self._active_tool_obj = self.tools.get(name)
        if self._active_tool_obj is not None:
            self._active_tool_obj.activated()
        for tool in config.ACTIVE_TOOLS:
            action = self.actions["tool_" + tool]
            action.blockSignals(True)
            action.setChecked(tool == name)
            action.blockSignals(False)
        self.status.set_tool(name)
        if self.paste is None:
            self.view.unsetCursor()

    def _cell_pressed(self, cell, button, modifiers):
        if self._active_tool_obj:
            self._active_tool_obj.press(cell, button, modifiers)

    def _cell_moved(self, cell, buttons, modifiers):
        if self._active_tool_obj:
            self._active_tool_obj.move(cell, buttons, modifiers)

    def _cell_released(self, cell, button, modifiers):
        if self._active_tool_obj:
            self._active_tool_obj.release(cell, button, modifiers)

    # ==================================================================
    # Data change propagation
    # ==================================================================
    def _cells_changed(self, rect):
        self.scene.update_region(rect)
        self.color_panel.schedule_usage_refresh()

    def _grid_toggled(self):
        self.scene.update()
        self._sync_view_checks()

    def _sync_view_checks(self):
        g = self.project.grid
        act = self.actions
        for key, value in (("show_grid", g.visible),
                           ("show_numbers", g.show_numbers),
                           ("show_center", g.show_center_lines),
                           ("show_symbols", getattr(g, "show_symbols",
                                                    False))):
            act[key].blockSignals(True)
            act[key].setChecked(bool(value))
            act[key].blockSignals(False)
        act["show_ref"].blockSignals(True)
        act["show_ref"].setChecked(self.project.reference_visible)
        act["show_ref"].blockSignals(False)

    # ==================================================================
    # Color handling
    # ==================================================================
    def current_color(self):
        return self.project.current_color

    def set_current_color(self, rgb, from_widget=False, from_tool=False):
        rgb, code = self.project.resolve_color(rgb)
        if self.project.palette.get(rgb) is None:
            self.project.ensure_color_in_palette(rgb, code)
        if not from_widget:
            self.color_panel.color_widget.set_color(rgb)
        self.project.set_current_color(rgb)

    def _color_changed(self, rgb):
        if self.color_panel.color_widget.color() != rgb:
            self.color_panel.color_widget.set_color(rgb)

    def pick_color_dialog(self):
        color = QColorDialog.getColor(QColor(*self.project.current_color),
                                      self, tr("panel.pick_color"))
        if color.isValid():
            self.set_current_color((color.red(), color.green(),
                                    color.blue()))

    def _ref_opacity_changed(self, value):
        if self.project.reference is not None:
            self.project.reference.opacity = value / 100.0
            self.scene.update()
            self.project.reference_changed.emit()

    def status_hint(self, _color):  # pipette feedback hook
        pass

    def selection_changed(self):
        rect = self.scene.selection_overlay.rect()
        if rect is None:
            self.status.set_message(tr("status.no_selection"))
        else:
            self.status.set_message(tr("status.selection", w=rect.width(),
                                       h=rect.height()))

    # ==================================================================
    # Undo / redo
    # ==================================================================
    def undo(self):
        self.project.history.undo()

    def redo(self):
        self.project.history.redo()

    def update_undo_actions(self):
        h = self.project.history
        self.actions["undo"].setEnabled(h.can_undo())
        self.actions["redo"].setEnabled(h.can_redo())

    def execute_command(self, command, reexecute=True):
        self.project.execute_command(command, reexecute=reexecute)

    # ==================================================================
    # Selection operations (ТЗ 5.3)
    # ==================================================================
    def _selection_rect(self):
        return self.scene.selection_overlay.rect()

    def select_all(self):
        self.scene.selection_overlay.set_region(
            QRect(0, 0, self.project.data.width, self.project.data.height))
        self.selection_changed()

    def deselect(self):
        if self.paste is not None:
            self.cancel_paste()
            return
        self.scene.selection_overlay.clear()
        self.selection_changed()

    def _selection_deltas(self, new_color):
        """Deltas for all painted cells of the selection -> new_color."""
        data = self.project.data
        rect = self._selection_rect()
        deltas = []
        if rect is None:
            return deltas
        rect = rect.intersected(QRect(0, 0, data.width, data.height))
        for y in range(rect.top(), rect.bottom() + 1):
            for x in range(rect.left(), rect.right() + 1):
                old = data.get_cell(x, y)
                if old != new_color:
                    deltas.append((x, y, old, new_color))
        return deltas

    def fill_selection(self):
        rect = self._selection_rect()
        if rect is None:
            self.status.set_message(tr("dlg.select_first"))
            return
        deltas = self._selection_deltas(self.project.current_color)
        if deltas:
            self.execute_command(CellsChangeCommand(
                self.project.data, deltas, "fill_selection"))

    def delete_selection(self):
        rect = self._selection_rect()
        if rect is None:
            return
        deltas = self._selection_deltas(None)
        if deltas:
            self.execute_command(CellsChangeCommand(
                self.project.data, deltas, "delete"))
            if platform.system() != "Windows":
                pass  # keep selection

    def copy_selection(self):
        rect = self._selection_rect()
        if rect is None:
            self.status.set_message(tr("dlg.select_first"))
            return
        data = self.project.data
        rect = rect.intersected(QRect(0, 0, data.width, data.height))
        cells = {}
        for y in range(rect.top(), rect.bottom() + 1):
            for x in range(rect.left(), rect.right() + 1):
                color = data.get_cell(x, y)
                if color is not None:
                    cells[(x - rect.left(), y - rect.top())] = color
        self.clipboard_cells = cells
        self.clipboard_size = (rect.width(), rect.height())

    def cut_selection(self):
        rect = self._selection_rect()
        if rect is None:
            self.status.set_message(tr("dlg.select_first"))
            return
        self.copy_selection()
        self.delete_selection()

    def paste_clipboard(self):
        if not self.clipboard_cells:
            return
        self.start_paste(self.clipboard_cells, self.clipboard_size,
                         source="clipboard", name=None)

    # ==================================================================
    # Paste mode (clipboard & patterns, ТЗ 5.3.2, 5.6.3)
    # ==================================================================
    def start_paste(self, rel_cells, size, source, name):
        if self.paste is not None:
            self.cancel_paste()
        anchor = self.view.center_cell()
        self.paste = {
            "cells": dict(rel_cells),
            "size": tuple(size),
            "source": source,
            "name": name,
        }
        self.scene.ghost.set_cells(rel_cells, size[0], size[1])
        self.scene.ghost.set_anchor(anchor[0], anchor[1])
        self.view.paste_mode = True
        if source == "pattern":
            self.status.set_message(
                tr("pt.inserted", name=name) + "  [Enter / Escape]")

    def move_paste(self, dx, dy):
        if self.paste is None:
            return
        ax, ay = self.scene.ghost.anchor
        data = self.project.data
        ax = max(-self.paste["size"][0], min(data.width, ax + dx))
        ay = max(-self.paste["size"][1], min(data.height, ay + dy))
        self.scene.ghost.set_anchor(ax, ay)
        self.scene.update()

    def transform_paste(self, kind):
        if self.paste is None:
            return
        ghost = self.scene.ghost
        {"rot_cw": ghost.rotate_cw, "rot_ccw": ghost.rotate_ccw,
         "flip_h": ghost.flip_h, "flip_v": ghost.flip_v}[kind]()
        self.paste["size"] = ghost.size
        self.scene.update()

    def apply_paste(self):
        if self.paste is None:
            return
        ax, ay = self.scene.ghost.anchor
        cells = dict(self.paste["cells"])
        # non-destructive check (ТЗ 5.3.3)
        probe = PasteCommand(self.project.data, cells, ax, ay,
                             overwrite=True)
        conflicts = probe.conflicts()
        overwrite = True
        if conflicts:
            box = QMessageBox(self)
            box.setWindowTitle(tr("dlg.overwrite_title"))
            box.setText(tr("dlg.overwrite_text"))
            ow = box.addButton(tr("dlg.overwrite_yes"),
                               QMessageBox.ButtonRole.YesRole)
            only_empty = box.addButton(tr("dlg.overwrite_no"),
                                       QMessageBox.ButtonRole.NoRole)
            cancel = box.addButton(tr("misc.cancel"),
                                   QMessageBox.ButtonRole.RejectRole)
            box.exec()
            clicked = box.clickedButton()
            if clicked is cancel:
                return
            overwrite = clicked is ow
            del only_empty
        cmd = PasteCommand(self.project.data, cells, ax, ay,
                           overwrite=overwrite)
        self.execute_command(cmd)
        source = self.paste["source"]
        name = self.paste["name"]
        self.cancel_paste()
        self._set_tool(self.project.active_tool or config.TOOL_BRUSH)
        if source == "pattern" and name:
            self.status.set_message(tr("pt.inserted", name=name))

    def cancel_paste(self):
        if self.paste is None:
            return
        self.paste = None
        self.scene.ghost.clear()
        self.view.paste_mode = False
        self.view.setFocus()

    # ==================================================================
    # Patterns (ТЗ 5.6)
    # ==================================================================
    def save_selection_pattern(self):
        rect = self._selection_rect()
        if rect is None:
            self.status.set_message(tr("dlg.select_first"))
            return
        cats = [c["name"] for c in self.library.categories()]
        dlg = PatternSaveDialog(cats, self)
        n = 1
        dlg.name_edit.setText(tr("misc.untitled_pattern") + "_%03d" % n)
        if not dlg.exec():
            return
        name, category = dlg.values()
        pattern = Pattern.from_selection(self.project.data, rect, name,
                                         category)
        if pattern.cell_count == 0:
            return
        self.library.add_pattern(pattern, category)
        self.pattern_panel.refresh()
        self.status.set_message(tr("pt.saved", name=name))

    def insert_pattern(self, cat, entry):
        try:
            pattern = self.library.load_pattern(cat, entry)
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(self, tr("dlg.error_title"),
                                tr("dlg.pattern_error", error=str(exc)))
            return
        self.start_paste(pattern.rel_cells(), (pattern.width, pattern.height),
                         source="pattern", name=pattern.name)

    def pattern_dropped(self, folder, file, cell):
        cat = None
        entry = None
        for c in self.library.categories():
            if c["folder"] == folder:
                cat = c
                for e in c["patterns"]:
                    if e["file"] == file:
                        entry = e
                        break
                break
        if cat is None or entry is None:
            return
        self.insert_pattern(cat, entry)
        if cell is not None and self.paste is not None:
            self.scene.ghost.set_anchor(cell[0], cell[1])
            self.scene.update()

    def import_pattern(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("patterns.import"), "", "Pattern (*.json)")
        if not path:
            return
        try:
            self.library.import_file(path, tr("misc.default_category"))
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(self, tr("dlg.error_title"),
                                tr("dlg.pattern_error", error=str(exc)))
            return
        self.pattern_panel.refresh()

    def manage_library(self):
        # the library panel itself is the manager; open + focus
        self.patterns_dock.show()
        self.pattern_panel.refresh()
        self.pattern_panel.new_cat_btn.setFocus()

    def rename_pattern_dialog(self, cat, entry):
        name, ok = QInputDialog.getText(self, tr("patterns.rename"),
                                        tr("pt.name"), text=entry["name"])
        if ok and name.strip():
            self.library.rename_pattern(cat, entry, name.strip())
            self.pattern_panel.refresh()

    def delete_pattern_dialog(self, cat, entry):
        if QMessageBox.question(
                self, tr("patterns.delete"),
                tr("patterns.delete_pattern_q", name=entry["name"])) == \
                QMessageBox.StandardButton.Yes:
            self.library.delete_pattern(cat, entry)
            self.pattern_panel.refresh()

    def rename_category_dialog(self, cat):
        name, ok = QInputDialog.getText(self, tr("patterns.rename"),
                                        tr("patterns.category_name"),
                                        text=cat["name"])
        if ok and name.strip():
            if self.library.rename_category(cat, name.strip()):
                self.pattern_panel.refresh()

    def delete_category_dialog(self, cat):
        if QMessageBox.question(
                self, tr("patterns.delete"),
                tr("patterns.delete_category_q", name=cat["name"])) == \
                QMessageBox.StandardButton.Yes:
            self.library.delete_category(cat)
            self.pattern_panel.refresh()

    # ==================================================================
    # Projects
    # ==================================================================
    def new_project(self):
        if not self._confirm_save():
            return
        dlg = NewProjectDialog(self)
        if not dlg.exec():
            return
        v = dlg.values()
        reference = None
        if v["ref_path"]:
            reference = ReferenceImage.from_file(
                v["ref_path"], 0.5, v["ref_scale"])
            if reference is None:
                QMessageBox.warning(self, tr("dlg.error_title"),
                                    tr("np.error_image",
                                       path=v["ref_path"]))
        w, h = v["width"], v["height"]
        if v["from_image"] and reference is not None:
            img = reference.qimage()
            w = max(config.MIN_CANVAS_SIZE,
                    min(config.MAX_CANVAS_SIZE,
                        int(img.width() * v["scale"])))
            h = max(config.MIN_CANVAS_SIZE,
                    min(config.MAX_CANVAS_SIZE,
                        int(img.height() * v["scale"])))
        self.project.new_project(v["name"], w, h, v["max_colors"],
                                 v["palette_mode"], reference)
        self.project.language = tr  # keep current language (set below)
        self.project.language = _current_lang()
        self.project.reference_visible = True
        self.scene.set_canvas_size(w, h)
        self.scene.selection_overlay.clear()
        self.view.fit_canvas()
        self.color_panel.refresh()
        self._update_canvas_button()
        self._sync_view_checks()
        self.status.zoom_slider.set_cell_size(self.view.cell_size())
        # ask where to store the new project
        self.save_project_as()

    def open_project(self):
        if not self._confirm_save():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, tr("file.open"), "", config.FILE_FILTER)
        if not path:
            return
        self.load_project(path)

    def load_project(self, path):
        try:
            self.project.load(path)
        except Exception as exc:
            QMessageBox.critical(self, tr("dlg.error_title"),
                                 tr("dlg.open_error", error=str(exc)))
            return
        self.project.reference_visible = True
        self.scene.set_canvas_size(self.project.data.width,
                                   self.project.data.height)
        self.scene.selection_overlay.clear()
        self.view.fit_canvas()
        self.color_panel.refresh()
        self.pattern_panel.refresh()
        self._update_canvas_button()
        self._sync_view_checks()
        self._set_tool(self.project.active_tool)
        self.status.zoom_slider.set_cell_size(self.view.cell_size())
        set_language(self.project.language)
        self.add_recent(path)
        self.status.set_message(tr("status.loaded", path=path))
        self.ref_slider.setValue(int(self.project.reference.opacity * 100)
                                 if self.project.reference else 50)

    def save_project(self):
        if not self.project.file_path:
            return self.save_project_as()
        try:
            self.project.save()
        except Exception as exc:
            QMessageBox.critical(self, tr("dlg.error_title"),
                                 tr("dlg.save_error", error=str(exc)))
            return False
        self.add_recent(self.project.file_path)
        self.status.set_message(tr("status.saved",
                                   path=self.project.file_path))
        return True

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self, tr("file.save_as"),
            (self.project.name or "project") + config.FILE_EXTENSION,
            config.FILE_FILTER)
        if not path:
            return False
        if not path.lower().endswith(config.FILE_EXTENSION):
            path += config.FILE_EXTENSION
        try:
            self.project.save(path)
        except Exception as exc:
            QMessageBox.critical(self, tr("dlg.error_title"),
                                 tr("dlg.save_error", error=str(exc)))
            return False
        self.add_recent(path)
        self.status.set_message(tr("status.saved", path=path))
        return True

    def _confirm_save(self):
        if not self.project.modified:
            return True
        box = QMessageBox(self)
        box.setWindowTitle(tr("app.title"))
        box.setText(tr("dlg.save_changes"))
        yes = box.addButton(tr("misc.yes"), QMessageBox.ButtonRole.YesRole)
        no = box.addButton(tr("misc.no"), QMessageBox.ButtonRole.NoRole)
        cancel = box.addButton(tr("misc.cancel"),
                               QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is cancel:
            return False
        if box.clickedButton() is yes:
            return self.save_project()
        return True

    # -- recent projects (ТЗ 4.2) --------------------------------------
    def recent_projects(self):
        files = self.settings.value("recent_projects", []) or []
        if isinstance(files, str):
            files = [files]
        return [f for f in files if f and os.path.exists(f)]

    def add_recent(self, path):
        files = self.recent_projects()
        path = os.path.abspath(path)
        if path in files:
            files.remove(path)
        files.insert(0, path)
        self.settings.setValue("recent_projects",
                               files[:config.RECENT_PROJECTS_MAX])

    def rebuild_recent_menu(self):
        menu = getattr(self, "recent_menu", None)
        if menu is None:
            return
        menu.clear()
        files = self.recent_projects()
        if not files:
            empty = menu.addAction(tr("file.recent_empty"))
            empty.setEnabled(False)
        for f in files:
            menu.addAction(f, lambda p=f: (self._confirm_save() and
                                           self.load_project(p)))
        menu.addSeparator()
        menu.addAction(tr("file.clear_recent"),
                       lambda: self.settings.setValue("recent_projects", []))

    # ==================================================================
    # Reference & export
    # ==================================================================
    def import_reference(self):
        dlg = ReferenceDialog(parent=self)
        if not dlg.exec():
            return
        path, mode, opacity = dlg.values()
        if not path:
            return
        ref = ReferenceImage.from_file(path, opacity, mode)
        if ref is None:
            QMessageBox.warning(self, tr("dlg.error_title"),
                                tr("dlg.import_ref_error", error=path))
            return
        self.project.reference = ref
        self.project.reference_visible = True
        self._sync_view_checks()
        self.project.reference_changed.emit()
        self.project.set_modified()
        self.ref_slider.setValue(int(opacity * 100))
        self.status.set_message(tr("ir.imported"))

    def export_image(self):
        dlg = ExportDialog(self.project, self)
        if not dlg.exec():
            return
        opt = dlg.options()
        path = dlg.export_path()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            img = export_render(self.project, opt)
            final = save_image(img, path, opt.fmt)
            self.status.set_message(tr("exp.done", path=final))
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, tr("dlg.error_title"),
                                 tr("exp.error", error=str(exc)))
            return
        QApplication.restoreOverrideCursor()

    # ==================================================================
    # Dialogs
    # ==================================================================
    def grid_settings_dialog(self):
        dlg = GridSettingsDialog(self.project.grid, self)
        if dlg.exec():
            self.project.grid_changed.emit()
            self.project.set_modified()

    def canvas_size_dialog(self):
        dlg = CanvasSizeDialog(self.project, self)
        if not dlg.exec():
            return
        w, h = dlg.values()
        cmd = CanvasResizeCommand(self.project.data, w, h)
        self.execute_command(cmd)
        self.scene.set_canvas_size(w, h)
        self._update_canvas_button()
        self.status.set_message(tr("cs.applied", w=w, h=h))

    def _update_canvas_button(self):
        btn = getattr(self.toolbar, "canvas_size_btn", None)
        if btn:
            btn.setText("%d x %d" % (self.project.data.width,
                                     self.project.data.height))

    # ==================================================================
    # Language (ТЗ 1.5)
    # ==================================================================
    def switch_language(self, lang):
        set_language(lang)
        self.project.language = lang

    def retranslate(self):
        for key, action in self.actions.items():
            if key.endswith(":key"):
                continue
            text_key = self.actions.get(key + ":key")
            if text_key:
                action.setText(tr(text_key))
                if key.startswith("tool_"):
                    action.setToolTip(tr("hint." + key[5:]))
        build_menu_bar(self)
        tb_retranslate(self)
        self.color_dock.setWindowTitle(tr("panel.current_color"))
        self.patterns_dock.setWindowTitle(tr("patterns.library"))
        self.color_panel.retranslate()
        self.pattern_panel.retranslate()
        self.status.retranslate()
        self._update_title()

    # ==================================================================
    # Startup recovery (ТЗ 5.10.4)
    # ==================================================================
    def _recover_autosaves(self):
        from ..core.autosave import AutoSaveManager
        files = AutoSaveManager.list_autosaves()
        if not files:
            return
        box = QMessageBox(self)
        box.setWindowTitle(tr("dlg.recover_title"))
        box.setText(tr("dlg.recover_text"))
        restore = box.addButton(tr("dlg.recover_open"),
                                QMessageBox.ButtonRole.AcceptRole)
        skip = box.addButton(tr("misc.cancel"),
                             QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is restore:
            from PyQt6.QtWidgets import QInputDialog
            path, ok = QInputDialog.getItem(
                self, tr("dlg.recover_title"), tr("dlg.recover_list"),
                [os.path.basename(f) for f in files], 0, False)
            if ok:
                full = os.path.join(config.autosave_dir(), path)
                self.load_project(full)
                self.project.set_modified(True)
        else:
            del skip

    # ==================================================================
    # Context menu (ТЗ 4.8)
    # ==================================================================
    def _context_menu(self, pos):
        menu = QMenu(self)
        menu.addAction(tr("panel.pick_color"), self.pick_color_dialog)
        menu.addAction(tr("tools.pipette"),
                       lambda: self._set_tool(config.TOOL_PIPETTE))
        menu.addSeparator()
        menu.addAction(self.actions["copy"])
        menu.addAction(self.actions["paste"])
        menu.addAction(self.actions["cut"])
        menu.addAction(self.actions["delete_sel"])
        menu.addSeparator()
        menu.addAction(tr("patterns.save_sel"),
                       self.save_selection_pattern)
        if self.paste is not None:
            menu.addSeparator()
            menu.addAction(tr("patterns.move_to") + " ↻",
                           lambda: self.transform_paste("rot_cw"))
            menu.addAction(tr("patterns.move_to") + " ↺",
                           lambda: self.transform_paste("rot_ccw"))
            menu.addAction("⇔",
                           lambda: self.transform_paste("flip_h"))
            menu.addAction("⇅",
                           lambda: self.transform_paste("flip_v"))
            menu.addAction(tr("misc.apply") + " (Enter)",
                           self.apply_paste)
        menu.exec(self.view.viewport().mapToGlobal(pos))

    # ==================================================================
    # Window state
    # ==================================================================
    def _update_title(self):
        name = self.project.name or tr("app.untitled")
        star = "*" if self.project.modified else ""
        self.setWindowTitle("%s%s — %s" % (name, star, tr("app.title")))

    def _restore_ui_state(self):
        geo = self.settings.value("window/geometry")
        if geo:
            self.restoreGeometry(geo)
        state = self.settings.value("window/state")
        if state:
            self.restoreState(state)
        self.resize(max(self.width(), 1280), max(self.height(), 760))

    def closeEvent(self, event):
        if not self._confirm_save():
            event.ignore()
            return
        self.project.autosave.shutdown()
        self.settings.setValue("window/geometry", self.saveGeometry())
        self.settings.setValue("window/state", self.saveState())
        super().closeEvent(event)


# ----------------------------------------------------------------------
# Tool context: the interface tools use to talk to the app
# ----------------------------------------------------------------------
class _ToolContext:
    def __init__(self, window):
        self.window = window

    @property
    def project(self):
        return self.window.project

    @property
    def view(self):
        return self.window.view

    @property
    def scene(self):
        return self.window.scene

    def execute_command(self, command, reexecute=True):
        self.window.execute_command(command, reexecute=reexecute)

    def current_color(self):
        return self.window.current_color()

    def set_current_color(self, rgb, from_tool=False):
        self.window.set_current_color(rgb)

    def selection_changed(self):
        self.window.selection_changed()

    def status_hint(self, color):
        self.window.status_hint(color)


def QTime_Now():  # small helper to avoid an extra import at the top
    from PyQt6.QtCore import QTime
    return QTime.currentTime().toString("HH:mm:ss")


def _current_lang():
    from ..i18n import language
    return language()
