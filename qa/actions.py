# -*- coding: utf-8 -*-
"""User-action vocabulary for the QA scenario generators.

Each action mimics a real user manipulation through the same code paths
the GUI uses (Qt actions, controller methods, dialog hooks).  `pre` is a
cheap precondition so generators/monkey don't waste steps on no-ops.
"""
import math
import random

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from mosaic_editor import config
from mosaic_editor.core.commands.cell_commands import CanvasResizeCommand
from mosaic_editor.core.export import ExportOptions, render as export_render
from mosaic_editor.core.export import save_image
from mosaic_editor.core.project import ReferenceImage

from .harness import cell_to_viewport, rand_cell

LEFT = Qt.MouseButton.LeftButton
NOMOD = Qt.KeyboardModifier.NoModifier


def _stroke(h, rng, points):
    """Simulate a freehand stroke through the tool controller."""
    pts = [p for p in points if h.win.project.data.in_bounds(*p)]
    if not pts:
        pts = [(0, 0)]
    h.win._cell_pressed(pts[0], LEFT, NOMOD)
    for p in pts[1:]:
        h.win._cell_moved(p, LEFT, NOMOD)
    h.win._cell_released(pts[-1], LEFT, NOMOD)


def _polyline(rng, h, n=5):
    w, hh = h.win.project.data.width, h.win.project.data.height
    x, y = rand_cell(rng, w, hh)
    pts = [(x, y)]
    for _ in range(n):
        x = min(w - 1, max(0, x + rng.randint(-5, 5)))
        y = min(hh - 1, max(0, y + rng.randint(-5, 5)))
        pts.append((x, y))
    return pts


def _set_tool(h, name):
    h.win.actions["tool_" + name].setChecked(True)


def _trigger(h, key):
    h.win.actions[key].trigger()


def _mouse_cell_click(h, rng, drag=False):
    """Click/drag directly on the viewport through QTest (real event path)."""
    view = h.win.view
    w, hh = h.win.project.data.width, h.win.project.data.height
    c1 = rand_cell(rng, w, hh)
    pos1 = cell_to_viewport(view, *c1)
    r = view.viewport().rect()
    if not r.contains(pos1):
        pos1 = r.center()
    QTest.mousePress(view.viewport(), LEFT, NOMOD, pos1)
    if drag:
        for _ in range(3):
            c2 = rand_cell(rng, w, hh)
            pos2 = cell_to_viewport(view, *c2)
            if r.contains(pos2):
                QTest.mouseMove(view.viewport(), pos2)
                h.pump(1)
    QTest.mouseRelease(view.viewport(), LEFT, NOMOD, pos1)
    h.pump(1)


ACTIONS = {}


def action(name, weight=1.0, pre=None):
    def deco(fn):
        ACTIONS[name] = {"name": name, "weight": weight, "pre": pre,
                         "run": fn}
        return fn
    return deco


# -- tools -----------------------------------------------------------------
for _i, _tool in enumerate(config.ACTIVE_TOOLS):
    def _make(t):
        def run(h, rng, params):
            _set_tool(h, t)
        return run
    ACTIONS["tool." + _tool] = {"name": "tool." + _tool, "weight": 3,
                                "pre": None, "run": _make(_tool)}

# -- painting ---------------------------------------------------------------


@action("paint.stroke", 14)
def _paint_stroke(h, rng, params):
    _stroke(h, rng, _polyline(rng, h, rng.randint(2, 7)))


@action("paint.fill", 6)
def _fill(h, rng, params):
    _set_tool(h, config.TOOL_FILL)
    w, hh = h.win.project.data.width, h.win.project.data.height
    cell = rand_cell(rng, w, hh)
    h.win._cell_pressed(cell, LEFT, NOMOD)
    h.win._cell_released(cell, LEFT, NOMOD)


@action("paint.line", 6)
def _line(h, rng, params):
    _set_tool(h, config.TOOL_LINE)
    w, hh = h.win.project.data.width, h.win.project.data.height
    a, b = rand_cell(rng, w, hh), rand_cell(rng, w, hh)
    h.win._cell_pressed(a, LEFT, NOMOD)
    h.win._cell_moved(b, LEFT, NOMOD)
    h.win._cell_released(b, LEFT, NOMOD)


@action("paint.pipette", 4)
def _pipette(h, rng, params):
    _set_tool(h, config.TOOL_PIPETTE)
    w, hh = h.win.project.data.width, h.win.project.data.height
    cell = rand_cell(rng, w, hh)
    h.win._cell_pressed(cell, LEFT, NOMOD)


@action("paint.move_selection", 4,
        pre=lambda h: h.win.scene.selection_overlay.rect() is not None)
def _move_sel(h, rng, params):
    _set_tool(h, config.TOOL_MOVE)
    w, hh = h.win.project.data.width, h.win.project.data.height
    sel = h.win.scene.selection_overlay.rect()
    cell = (min(sel.center().x(), w - 1), min(sel.center().y(), hh - 1))
    dst = (min(w - 1, max(0, cell[0] + rng.randint(-6, 6))),
           min(hh - 1, max(0, cell[1] + rng.randint(-6, 6))))
    h.win._cell_pressed(cell, LEFT, NOMOD)
    h.win._cell_moved(dst, LEFT, NOMOD)
    h.win._cell_released(dst, LEFT, NOMOD)


@action("mouse.canvas_click", 3)
def _mouse_click(h, rng, params):
    _mouse_cell_click(h, rng, drag=False)


@action("mouse.canvas_drag", 3)
def _mouse_drag(h, rng, params):
    _mouse_cell_click(h, rng, drag=True)


# -- selection ---------------------------------------------------------------


@action("select.rect", 6)
def _select_rect(h, rng, params):
    _set_tool(h, config.TOOL_SELECT)
    w, hh = h.win.project.data.width, h.win.project.data.height
    a, b = rand_cell(rng, w, hh), rand_cell(rng, w, hh)
    mod = Qt.KeyboardModifier.NoModifier
    if h.win.scene.selection_overlay.rect() and rng.random() < 0.3:
        mod = Qt.KeyboardModifier.ShiftModifier
    h.win._cell_pressed(a, LEFT, mod)
    h.win._cell_moved(b, LEFT, mod)
    h.win._cell_released(b, LEFT, mod)


@action("select.all", 3)
def _select_all(h, rng, params):
    _trigger(h, "select_all")


@action("select.clear", 2)
def _deselect(h, rng, params):
    _trigger(h, "deselect")


# -- edit -----------------------------------------------------------------


@action("edit.undo", 6)
def _undo(h, rng, params):
    _trigger(h, "undo")


@action("edit.redo", 5)
def _redo(h, rng, params):
    _trigger(h, "redo")


@action("edit.copy", 5)
def _copy(h, rng, params):
    _trigger(h, "copy")


@action("edit.cut", 3)
def _cut(h, rng, params):
    _trigger(h, "cut")


@action("edit.delete", 4)
def _delete(h, rng, params):
    _trigger(h, "delete_sel")


@action("edit.paste", 5,
        pre=lambda h: bool(h.win.clipboard_cells))
def _paste(h, rng, params):
    _trigger(h, "paste")


@action("edit.fill_selection", 3,
        pre=lambda h: h.win.scene.selection_overlay.rect() is not None)
def _fill_sel(h, rng, params):
    h.win.fill_selection()


# -- paste mode -------------------------------------------------------------


@action("paste.nudge", 5, pre=lambda h: h.win.paste is not None)
def _paste_nudge(h, rng, params):
    h.win.view.setFocus()
    keys = [Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up,
            Qt.Key.Key_Down]
    QTest.keyClick(h.win.view, rng.choice(keys), NOMOD)
    h.pump(1)


@action("paste.apply", 6, pre=lambda h: h.win.paste is not None)
def _paste_apply(h, rng, params):
    h.win.view.setFocus()
    QTest.keyClick(h.win.view, Qt.Key.Key_Return, NOMOD)
    h.pump(2)


@action("paste.cancel", 3, pre=lambda h: h.win.paste is not None)
def _paste_cancel(h, rng, params):
    h.win.view.setFocus()
    QTest.keyClick(h.win.view, Qt.Key.Key_Escape, NOMOD)
    h.pump(1)


@action("paste.transform", 5, pre=lambda h: h.win.paste is not None)
def _paste_transform(h, rng, params):
    h.win.transform_paste(rng.choice(["rot_cw", "rot_ccw",
                                      "flip_h", "flip_v"]))


# -- colors / palette ----------------------------------------------------------


@action("color.set_rgb", 8)
def _color_rgb(h, rng, params):
    h.win.set_current_color((rng.randint(0, 255), rng.randint(0, 255),
                             rng.randint(0, 255)))


@action("color.hex_edit", 3)
def _color_hex(h, rng, params):
    cw = h.win.color_panel.color_widget
    cw.hex_edit.setText("#%02X%02X%02X" % (rng.randint(0, 255),
                                           rng.randint(0, 255),
                                           rng.randint(0, 255)))
    cw.hex_edit.editingFinished.emit()


@action("color.dialog", 3)
def _color_dialog(h, rng, params):
    _trigger(h, "pick_color")


@action("palette.add_current", 4)
def _palette_add(h, rng, params):
    h.win.color_panel._add_current_color()


@action("palette.remove", 2,
        pre=lambda h: len(h.win.project.palette.colors) > 0)
def _palette_remove(h, rng, params):
    colors = h.win.project.palette.colors
    c = rng.choice(colors)
    h.win.color_panel._remove_palette_color(c.rgb)


@action("palette.manager", 2)
def _palette_mgr(h, rng, params):
    from mosaic_editor.ui.dialogs.palette_dialog import PaletteDialog
    dlg = PaletteDialog(h.win.project)
    if h.win.project.palette.max_colors > len(h.win.project.palette):
        dlg.table.selectRow(rng.randrange(
            0, max(1, min(dlg.table.rowCount(), 20))))
        dlg._add_selected()
    dlg.accept()


# -- view / navigation ------------------------------------------------------


@action("view.zoom_in", 3)
def _zoom_in(h, rng, params):
    _trigger(h, "zoom_in")


@action("view.zoom_out", 3)
def _zoom_out(h, rng, params):
    _trigger(h, "zoom_out")


@action("view.zoom_100", 2)
def _zoom_100(h, rng, params):
    _trigger(h, "zoom_100")


@action("view.fit", 3)
def _fit(h, rng, params):
    _trigger(h, "fit")


@action("view.zoom_slider", 3)
def _zoom_slider(h, rng, params):
    h.win.status.zoom_slider.slider.setValue(rng.randint(0, 200))


@action("view.toggle_grid", 2)
def _toggle_grid(h, rng, params):
    a = h.win.actions["show_grid"]
    a.setChecked(not a.isChecked())


@action("view.toggle_numbers", 2)
def _toggle_numbers(h, rng, params):
    a = h.win.actions["show_numbers"]
    a.setChecked(not a.isChecked())


@action("view.toggle_center", 2)
def _toggle_center(h, rng, params):
    a = h.win.actions["show_center"]
    a.setChecked(not a.isChecked())


@action("view.toggle_symbols", 2)
def _toggle_symbols(h, rng, params):
    a = h.win.actions["show_symbols"]
    a.setChecked(not a.isChecked())


@action("view.toggle_ref", 2)
def _toggle_ref(h, rng, params):
    a = h.win.actions["show_ref"]
    a.setChecked(not a.isChecked())


@action("view.toggle_docks", 2)
def _toggle_docks(h, rng, params):
    dock = rng.choice([h.win.color_dock, h.win.patterns_dock])
    dock.setVisible(rng.random() < 0.7)


@action("ref.opacity_slider", 2,
        pre=lambda h: h.win.project.reference is not None)
def _ref_opacity(h, rng, params):
    h.win.ref_slider.setValue(rng.randint(0, 100))


# -- grid / canvas ----------------------------------------------------------


@action("grid.mutate", 3)
def _grid_mutate(h, rng, params):
    g = h.win.project.grid
    g.visible = rng.random() < 0.8
    g.thickness = rng.choice([0.5, 1.0, 2.0])
    g.opacity = rng.choice([0.3, 0.7, 1.0])
    g.bold_every_n = rng.choice([0, 5, 10, 16])
    g.show_numbers = rng.random() < 0.7
    g.show_center_lines = rng.random() < 0.5
    g.show_symbols = rng.random() < 0.5
    h.win.project.grid_changed.emit()


@action("grid.settings.dialog", 2)
def _grid_dialog(h, rng, params):
    h.win.grid_settings_dialog()


@action("canvas.resize.dialog", 2)
def _canvas_dialog(h, rng, params):
    h.win.canvas_size_dialog()


@action("canvas.resize.random", 4)
def _canvas_resize(h, rng, params):
    w = h.win.project.data.width
    hh = h.win.project.data.height
    new_w = min(config.MAX_CANVAS_SIZE, max(
        config.MIN_CANVAS_SIZE, w + rng.choice([-30, -10, 10, 30, 60])))
    new_h = min(config.MAX_CANVAS_SIZE, max(
        config.MIN_CANVAS_SIZE, hh + rng.choice([-30, -10, 10, 30, 60])))
    h.win.execute_command(CanvasResizeCommand(h.win.project.data,
                                              new_w, new_h))
    h.win.scene.set_canvas_size(new_w, new_h)
    h.win._update_canvas_button()


# -- projects / files ----------------------------------------------------------


@action("project.new", 3)
def _project_new(h, rng, params):
    _trigger(h, "new")
    h.pump(2)


@action("project.new.from_image", 2)
def _project_new_image(h, rng, params):
    from mosaic_editor import config as cfg
    from mosaic_editor.ui.dialogs.new_project_dialog import NewProjectDialog

    values = {"name": "qa_img", "from_image": True,
              "width": 40, "height": 40,
              "scale": rng.choice([0.5, 1.0, 2.0]),
              "max_colors": rng.randint(4, 100),
              "palette_mode": rng.choice(
                  [cfg.PALETTE_MODE_FREE, cfg.PALETTE_MODE_DMC,
                   cfg.PALETTE_MODE_ANCHOR, cfg.PALETTE_MODE_GAMMA,
                   cfg.PALETTE_MODE_COMBO]),
              "ref_path": rng.choice(h.policy.files["images"]),
              "ref_scale": rng.choice(
                  [cfg.REF_SCALE_ONE_TO_ONE, cfg.REF_SCALE_FIT,
                   cfg.REF_SCALE_STRETCH])}
    NewProjectDialog.values = lambda self: values
    try:
        _trigger(h, "new")
        h.pump(2)
    finally:
        del NewProjectDialog.values


@action("project.open", 3)
def _project_open(h, rng, params):
    _trigger(h, "open")
    h.pump(2)


@action("project.save", 4)
def _project_save(h, rng, params):
    _trigger(h, "save")
    h.pump(2)


@action("project.save_as", 3)
def _project_save_as(h, rng, params):
    _trigger(h, "save_as")
    h.pump(2)


@action("project.recent", 2)
def _project_recent(h, rng, params):
    recents = h.win.recent_projects()
    if recents:
        h.win.load_project(rng.choice(recents))
        h.pump(2)


@action("ref.import", 3)
def _ref_import(h, rng, params):
    _trigger(h, "import_ref")
    h.pump(2)


@action("ref.remove", 2, pre=lambda h: h.win.project.reference is not None)
def _ref_remove(h, rng, params):
    h.win.project.reference = None
    h.win.project.reference_changed.emit()


@action("export.dialog", 3)
def _export_dialog(h, rng, params):
    _trigger(h, "export_img")
    h.pump(3)


@action("export.random_options", 2)
def _export_random(h, rng, params):
    import os
    opt = ExportOptions(
        cell_px=rng.choice([2, 4, 8, 16, 32]),
        grid=rng.random() < 0.7, bold=rng.random() < 0.5,
        numbers=rng.random() < 0.4, symbols=rng.random() < 0.4,
        reference=rng.random() < 0.3, legend=rng.random() < 0.6,
        fmt=rng.choice(["PNG", "JPG", "BMP"]))
    try:
        img = export_render(h.win.project, opt)
        save_image(img, h.policy.save_path("qa_direct_export",
                                           opt.fmt.lower()), opt.fmt)
    except ValueError:
        pass  # too-large guard is a valid outcome


# -- patterns --------------------------------------------------------------


@action("pattern.save_selection", 4)
def _pattern_save(h, rng, params):
    if h.win.scene.selection_overlay.rect() is None:
        h.win.actions["tool_select"].setChecked(True)
        w, hh = h.win.project.data.width, h.win.project.data.height
        a = rand_cell(rng, max(1, w - 8), max(1, hh - 8))
        b = (a[0] + rng.randint(2, 8), a[1] + rng.randint(2, 8))
        h.win._cell_pressed(a, LEFT, NOMOD)
        h.win._cell_moved(b, LEFT, NOMOD)
        h.win._cell_released(b, LEFT, NOMOD)
    _trigger(h, "save_pattern")
    h.pump(2)


@action("pattern.insert", 4,
        pre=lambda h: any(c.get("patterns")
                          for c in h.win.library.categories()))
def _pattern_insert(h, rng, params):
    cats = [c for c in h.win.library.categories() if c.get("patterns")]
    cat = rng.choice(cats)
    entry = rng.choice(cat["patterns"])
    h.win.insert_pattern(cat, entry)
    h.pump(2)


@action("pattern.import", 2)
def _pattern_import(h, rng, params):
    _trigger(h, "import_pattern")
    h.pump(2)


@action("pattern.library.manage", 2)
def _pattern_manage(h, rng, params):
    _trigger(h, "manage_library")


@action("pattern.reorganize", 2,
        pre=lambda h: any(c.get("patterns")
                          for c in h.win.library.categories()))
def _pattern_reorganize(h, rng, params):
    cats = [c for c in h.win.library.categories()]
    cat = rng.choice(cats)
    if cat.get("patterns"):
        entry = rng.choice(cat["patterns"])
        op = rng.choice(["rename", "delete", "move"])
        if op == "rename":
            h.win.rename_pattern_dialog(cat, entry)
        elif op == "delete":
            h.win.delete_pattern_dialog(cat, entry)
        else:
            others = [c["name"] for c in cats if c is not cat]
            if others:
                h.win.pattern_panel._move_pattern(cat, entry,
                                                  rng.choice(others))
    else:
        h.win.rename_category_dialog(cat)


# -- settings / language / app ------------------------------------------------


@action("autosave.settings", 2)
def _autosave_settings(h, rng, params):
    p = h.win.project
    p.autosave_enabled = rng.random() < 0.7
    p.autosave_interval_sec = rng.choice([0, 5, 30, 120])
    p.autosave_interval_act = rng.choice([0, 3, 30, 100])
    p.autosave.reconfigure()


@action("language.switch", 2)
def _language(h, rng, params):
    from mosaic_editor.i18n import language
    h.win.switch_language("ru" if language() == "en" else "en")
    h.pump(2)


@action("window.resize", 1)
def _win_resize(h, rng, params):
    h.win.resize(rng.randint(900, 1650), rng.randint(600, 1000))
    h.pump(2)


@action("window.close", 1)
def _win_close(h, rng, params):
    h.win.close()
    h.pump(2)


WEIGHTED = [(a["name"], a["weight"]) for a in ACTIONS.values()
            if a["name"] not in ("window.close",)]
