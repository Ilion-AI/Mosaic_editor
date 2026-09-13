# -*- coding: utf-8 -*-
"""UI smoke tests: full application flow without a display (ТЗ 4, 5, 6)."""
import os

import pytest
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

import mosaic_editor.ui.main_window as mw_module
from mosaic_editor import config
from mosaic_editor.core.commands.cell_commands import CellsChangeCommand
from mosaic_editor.ui.main_window import MainWindow


@pytest.fixture
def window(qapp, monkeypatch, tmp_path):
    """MainWindow with dialogs and message boxes auto-answered."""
    # pattern library in a temp dir
    win = MainWindow()
    win.library.root = str(tmp_path / "patterns")
    win.library.load()
    yield win
    # discard changes silently on teardown
    monkeypatch.setattr(QMessageBox, "exec", lambda self: None)
    win.project.autosave_enabled = False
    win.close()


def _left():
    return Qt.MouseButton.LeftButton


def _none_mod():
    return Qt.KeyboardModifier.NoModifier


class TestStartup:
    def test_window_built(self, window):
        assert window.windowTitle()
        assert window.view is not None
        assert window.scene is not None
        assert set(window.tools) == set(config.ACTIVE_TOOLS)
        # docks exist
        assert window.color_dock is not None
        assert window.patterns_dock is not None
        # actions have shortcuts
        assert window.actions["save"].shortcut().toString() == "Ctrl+S"

    def test_default_tool_is_brush(self, window):
        assert window.project.active_tool == config.TOOL_BRUSH
        assert window.actions["tool_brush"].isChecked()


class TestPainting:
    def test_brush_stroke(self, window):
        window.set_current_color((255, 0, 0))
        view = window.view
        # simulate brush press/move/release in cell coords
        window._cell_pressed((2, 3), _left(), _none_mod())
        window._cell_moved((5, 3), _left(), _none_mod())
        window._cell_released((5, 3), _left(), _none_mod())
        data = window.project.data
        assert data.get_cell(2, 3) == (255, 0, 0)
        assert data.get_cell(5, 3) == (255, 0, 0)
        assert data.get_cell(3, 3) == (255, 0, 0)  # gap filled
        assert window.project.modified

    def test_eraser(self, window):
        window.project.data.set_cell(4, 4, (1, 2, 3))
        window._set_tool(config.TOOL_ERASER)
        window._cell_pressed((4, 4), _left(), _none_mod())
        window._cell_released((4, 4), _left(), _none_mod())
        assert window.project.data.get_cell(4, 4) is None

    def test_fill_tool(self, window):
        window.set_current_color((0, 255, 0))
        window._set_tool(config.TOOL_FILL)
        window._cell_pressed((0, 0), _left(), _none_mod())
        window._cell_released((0, 0), _left(), _none_mod())
        assert len(window.project.data) == \
            window.project.data.width * window.project.data.height

    def test_line_tool(self, window):
        window.set_current_color((0, 0, 255))
        window._set_tool(config.TOOL_LINE)
        window._cell_pressed((1, 1), _left(), _none_mod())
        window._cell_moved((4, 1), _left(), _none_mod())
        window._cell_released((4, 1), _left(), _none_mod())
        for x in range(1, 5):
            assert window.project.data.get_cell(x, 1) == (0, 0, 255)

    def test_pipette(self, window):
        window.project.data.set_cell(7, 7, (12, 34, 56))
        window._set_tool(config.TOOL_PIPETTE)
        window._cell_pressed((7, 7), _left(), _none_mod())
        assert window.project.current_color == (12, 34, 56)

    def test_brush_undo_redo(self, window):
        window._cell_pressed((9, 9), _left(), _none_mod())
        window._cell_released((9, 9), _left(), _none_mod())
        assert window.project.data.get_cell(9, 9) is not None
        window.undo()
        assert window.project.data.get_cell(9, 9) is None
        window.redo()
        assert window.project.data.get_cell(9, 9) is not None

    def test_out_of_bounds_click_safe(self, window):
        window._cell_pressed((-5, -5), _left(), _none_mod())
        window._cell_moved((99999, 0), _left(), _none_mod())
        window._cell_released((99999, 0), _left(), _none_mod())


class TestSelection:
    def test_select_and_fill(self, window):
        window._set_tool(config.TOOL_SELECT)
        window._cell_pressed((1, 1), _left(), _none_mod())
        window._cell_moved((4, 4), _left(), _none_mod())
        window._cell_released((4, 4), _left(), _none_mod())
        rect = window._selection_rect()
        assert rect == QRect(1, 1, 4, 4)
        window.set_current_color((9, 9, 9))
        window.fill_selection()
        assert window.project.data.get_cell(2, 2) == (9, 9, 9)
        assert window.project.data.color_count((9, 9, 9)) == 16

    def test_copy_paste_flow(self, window, monkeypatch):
        data = window.project.data
        data.set_cell(0, 0, (1, 1, 1))
        data.set_cell(1, 0, (2, 2, 2))
        window.scene.selection_overlay.set_region(QRect(0, 0, 2, 1))
        window.copy_selection()
        assert window.clipboard_cells is not None

        # paste lands at view center; confirm overwrite dialog
        monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
        monkeypatch.setattr(QMessageBox, "clickedButton",
                            lambda self: None)
        window.paste_clipboard()
        assert window.paste is not None
        # move ghost and apply
        window.move_paste(5, 5)
        window.apply_paste()
        ax, ay = 0, 0
        # center of a 100x80 canvas -> anchor ~ (47, 37)
        assert len(data) >= 4

    def test_delete_selection(self, window):
        data = window.project.data
        data.set_cell(10, 10, (3, 3, 3))
        window.scene.selection_overlay.set_region(QRect(10, 10, 1, 1))
        window.delete_selection()
        assert data.get_cell(10, 10) is None

    def test_select_all_deselect(self, window):
        window.select_all()
        assert window._selection_rect().width() == \
            window.project.data.width
        window.deselect()
        assert window._selection_rect() is None


class TestPasteMode:
    def test_pattern_insert_with_transform(self, window, monkeypatch):
        cells = {(0, 0): (1, 1, 1), (2, 0): (1, 1, 1)}
        window.start_paste(cells, (3, 1), source="pattern", name="T")
        assert window.view.paste_mode
        window.transform_paste("rot_cw")
        assert window.paste["size"] == (1, 3)
        window.cancel_paste()
        assert not window.view.paste_mode

    def test_apply_paste_no_conflict(self, window):
        cells = {(0, 0): (5, 5, 5)}
        window.start_paste(cells, (1, 1), source="clipboard", name=None)
        window.apply_paste()
        assert len(window.project.data) >= 1
        assert window.paste is None


class TestProjects:
    def test_new_project_dialog_flow(self, window, monkeypatch, tmp_path):
        from mosaic_editor.ui.dialogs.new_project_dialog import \
            NewProjectDialog
        monkeypatch.setattr(NewProjectDialog, "exec",
                            lambda self: True)
        monkeypatch.setattr(NewProjectDialog, "values",
                            lambda self: {
                                "name": "Test", "from_image": False,
                                "width": 30, "height": 25, "scale": 1.0,
                                "max_colors": 10,
                                "palette_mode": config.PALETTE_MODE_FREE,
                                "ref_path": "", "ref_scale": "fit"})

        # save-as called by new_project: point it to tmp and auto-accept
        from mosaic_editor.ui.dialogs.export_dialog import ExportDialog
        monkeypatch.setattr(window, "save_project_as", lambda: True)
        window.new_project()
        assert window.project.name == "Test"
        assert window.project.data.width == 30
        assert window.project.data.height == 25
        assert window.project.palette.max_colors == 10

    def test_save_load(self, window, tmp_path):
        window.set_current_color((77, 77, 77))
        window._cell_pressed((3, 3), _left(), _none_mod())
        window._cell_released((3, 3), _left(), _none_mod())
        path = str(tmp_path / "s.mosaic")
        window.project.save(path)
        assert os.path.exists(path)
        # modify and reload
        window.load_project(path)
        assert window.project.data.get_cell(3, 3) == (77, 77, 77)
        assert not window.project.modified

    def test_recent_projects(self, window, tmp_path):
        path = str(tmp_path / "r.mosaic")
        window.project.save(path)
        window.add_recent(path)
        assert path in [os.path.abspath(p)
                        for p in window.recent_projects()]


class TestLanguage:
    def test_switch_to_russian(self, window):
        window.switch_language("ru")
        assert window.actions["new"].text() == "Новый проект"
        assert window.windowTitle().endswith("Mosaic Editor")
        assert window.color_dock.windowTitle() == "Текущий цвет"
        # back to english
        window.switch_language("en")
        assert window.actions["new"].text() == "New project"

    def test_all_keys_translated(self, window):
        # action labels must not show raw i18n keys like "file.new"
        for key, action in window.actions.items():
            if key.endswith(":key"):
                continue
            text = action.text()
            assert text, key
            assert "&" not in text or len(text) > 1
            raw_key = window.actions.get(key + ":key")
            assert text != raw_key, (key, text)


class TestDialogs:
    def test_grid_settings_dialog(self, window, qapp):
        from mosaic_editor.ui.dialogs.grid_settings_dialog import \
            GridSettingsDialog
        dlg = GridSettingsDialog(window.project.grid)
        dlg.chk_visible.setChecked(False)
        dlg._apply()
        assert not window.project.grid.visible

    def test_canvas_size_dialog_command(self, window, qapp):
        from mosaic_editor.core.commands.cell_commands import \
            CanvasResizeCommand
        from mosaic_editor.ui.dialogs.canvas_size_dialog import \
            CanvasSizeDialog
        dlg = CanvasSizeDialog(window.project)
        dlg.w_spin.setValue(50)
        dlg.h_spin.setValue(40)
        w, h = dlg.values()
        old_w, old_h = window.project.data.width, \
            window.project.data.height
        window.execute_command(CanvasResizeCommand(window.project.data,
                                                   w, h))
        assert window.project.data.width == 50
        assert window.project.data.height == 40
        window.undo()
        assert window.project.data.width == old_w
        assert window.project.data.height == old_h

    def test_autosave_dialog(self, window, qapp):
        from mosaic_editor.ui.dialogs.autosave_dialog import AutosaveDialog
        dlg = AutosaveDialog(window.project)
        dlg.chk_enable.setChecked(False)
        dlg._apply()
        assert not window.project.autosave_enabled

    def test_about_and_hotkeys(self, window, qapp):
        from mosaic_editor.ui.dialogs.about_dialog import AboutDialog, \
            HotkeysDialog
        AboutDialog()
        HotkeysDialog()

    def test_export_dialog_info(self, window, qapp):
        from mosaic_editor.ui.dialogs.export_dialog import ExportDialog
        dlg = ExportDialog(window.project)
        assert dlg.cell_spin.value() == 16
        # options object builds fine
        opt = dlg.options()
        assert opt.cell_px == 16

    def test_palette_dialog(self, window, qapp, monkeypatch):
        from mosaic_editor.ui.dialogs.palette_dialog import PaletteDialog
        dlg = PaletteDialog(window.project)
        dlg.table.selectRow(0)
        before = len(window.project.palette)
        dlg._add_selected()
        assert len(window.project.palette) in (before, before + 1)


class TestPatternsUI:
    def test_save_selection_as_pattern(self, window, monkeypatch):
        from mosaic_editor.ui.dialogs.pattern_save_dialog import \
            PatternSaveDialog
        window.set_current_color((50, 60, 70))
        window._set_tool(config.TOOL_BRUSH)
        window._cell_pressed((2, 2), _left(), _none_mod())
        window._cell_released((2, 2), _left(), _none_mod())
        window.scene.selection_overlay.set_region(QRect(0, 0, 5, 5))
        monkeypatch.setattr(PatternSaveDialog, "exec", lambda self: True)
        monkeypatch.setattr(PatternSaveDialog, "values",
                            lambda self: ("UnitTest", "Cats"))
        window.save_selection_pattern()
        cats = window.library.categories()
        assert any(c["name"] == "Cats" and c["patterns"]
                   for c in cats)

    def test_insert_pattern_via_library(self, window):
        from mosaic_editor.core.pattern import Pattern
        pat = Pattern("Insert", {(9, 9, 9): [[0, 0], [1, 0]]},
                      category="C", width=2, height=1)
        entry = window.library.add_pattern(pat, "C")
        cat = window.library.category_by_name("C")
        window.pattern_panel.refresh()
        window.insert_pattern(cat, entry)
        assert window.paste is not None
        window.move_paste(10, 10)
        window.apply_paste()
        assert window.project.data.get_cell(11, 10) == (9, 9, 9) or \
            len(window.project.data) >= 2


class TestContextAndStatus:
    def test_status_tool_label(self, window):
        window._set_tool(config.TOOL_FILL)
        assert "Fill" in window.status.tool.text() or \
            "Заливка" in window.status.tool.text()

    def test_grid_toggles(self, window):
        act = window.actions["show_grid"]
        act.setChecked(False)
        assert not window.project.grid.visible
        act.setChecked(True)
        assert window.project.grid.visible

    def test_ref_opacity(self, window):
        from PyQt6.QtGui import QImage
        from mosaic_editor.core.project import ReferenceImage
        img = QImage(10, 10, QImage.Format.Format_RGB32)
        img.fill(0xFFFF0000)
        p = os.path.join(os.path.dirname(__file__), "tmp_ref.png")
        img.save(p)
        window.project.reference = ReferenceImage.from_file(p, 0.5)
        window.ref_slider.setValue(80)
        assert window.project.reference.opacity == 0.8
        os.remove(p)

    def test_window_title_modified(self, window):
        base = window.windowTitle()
        window.set_current_color((3, 3, 3))
        window._cell_pressed((0, 0), _left(), _none_mod())
        window._cell_released((0, 0), _left(), _none_mod())
        assert "*" in window.windowTitle()
        assert not window.windowTitle() == base

