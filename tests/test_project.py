# -*- coding: utf-8 -*-
"""Tests: project persistence (ТЗ 3), palettes (ТЗ 5.7), patterns (ТЗ 5.6)."""
import os

import pytest

from mosaic_editor import config
from mosaic_editor.core.palette import (PaletteLibrary, ProjectPalette,
                                       available_libraries, load_library)
from mosaic_editor.core.pattern import Pattern, PatternLibraryManager
from mosaic_editor.core.project import GridSettings, Project, ReferenceImage


class TestBuiltinPalettes:
    def test_libraries_exist(self):
        assert set(available_libraries()) >= {"dmc", "anchor", "gamma"}

    @pytest.mark.parametrize("name", ["dmc", "anchor", "gamma"])
    def test_library_sizes(self, name):
        lib = load_library(name)
        assert len(lib.colors) >= 200

    def test_nearest(self):
        lib = load_library("dmc")
        thread = lib.nearest((0, 0, 0))
        assert thread.code == "DMC-310"  # black

    def test_project_palette_limit(self):
        pal = ProjectPalette(max_colors=3)
        assert pal.add((1, 0, 0)) is not None
        assert pal.add((2, 0, 0)) is not None
        assert pal.add((3, 0, 0)) is not None
        assert pal.add((4, 0, 0)) is None  # full
        assert pal.remove((1, 0, 0))
        assert pal.add((4, 0, 0)) is not None
        assert [c.index for c in pal.colors] == [0, 1, 2]


class TestProjectIO:
    def test_roundtrip(self, qapp, tmp_path):
        p = Project()
        p.data.set_size(60, 50)
        p.data.set_cell(3, 4, (10, 20, 30))
        p.palette.add((10, 20, 30), "Red", "DMC-321")
        p.grid.thickness = 2.5
        p.set_current_color((1, 2, 3))
        p.active_tool = config.TOOL_LINE
        path = str(tmp_path / "proj.mosaic")
        p.save(path)

        q = Project()
        q.load(path)
        assert q.name == p.name
        assert q.data.width == 60 and q.data.height == 50
        assert q.data.get_cell(3, 4) == (10, 20, 30)
        assert q.palette.get((10, 20, 30)).thread_code == "DMC-321"
        assert q.grid.thickness == 2.5
        assert q.current_color == (1, 2, 3)
        assert q.active_tool == config.TOOL_LINE
        assert not q.modified

    def test_reference_roundtrip(self, qapp, tmp_path):
        from PyQt6.QtGui import QImage
        img = QImage(30, 20, QImage.Format.Format_RGB32)
        img.fill(0xFF00FF00)
        ref_path = str(tmp_path / "ref.png")
        img.save(ref_path)
        p = Project()
        p.data.set_size(40, 40)
        p.reference = ReferenceImage.from_file(ref_path, 0.7,
                                               config.REF_SCALE_FIT)
        path = str(tmp_path / "proj2.mosaic")
        p.save(path)
        q = Project()
        q.load(path)
        assert q.reference is not None
        assert q.reference.opacity == 0.7
        rect = q.reference.target_rect(40, 40)
        assert rect.width() <= 40 and rect.height() <= 40

    def test_corrupt_file(self, qapp, tmp_path):
        path = str(tmp_path / "bad.mosaic")
        with open(path, "w") as f:
            f.write("not a database")
        q = Project()
        with pytest.raises(Exception):
            q.load(path)

    def test_autosave_atomic(self, qapp, tmp_path):
        p = Project()
        p.data.set_size(20, 20)
        path = str(tmp_path / "atom.mosaic")
        p.save(path)
        p.data.set_cell(5, 5, (1, 1, 1))
        p.save(path, )  # second save via tmp + replace
        q = Project()
        q.load(path)
        assert q.data.get_cell(5, 5) == (1, 1, 1)
        assert not os.path.exists(path + ".tmp")


class TestGridSettings:
    def test_defaults(self):
        g = GridSettings()
        assert g.color == config.GRID_COLOR_DEFAULT
        assert g.bold_every_n == config.GRID_BOLD_EVERY_DEFAULT
        assert g.visible

    def test_db_roundtrip(self):
        g = GridSettings()
        g.center_line_color = "#123456"
        g.show_center_lines = True
        g2 = GridSettings.from_db(g.to_db())
        assert g2.center_line_color == "#123456"


class TestPatterns:
    def test_pattern_from_selection_and_json(self, qapp):
        data = qapp and None
        from mosaic_editor.core.mosaic_data import MosaicData
        d = MosaicData(50, 50)
        d.set_cell(3, 2, (255, 0, 0))
        d.set_cell(4, 2, (0, 255, 0))
        pat = Pattern.from_selection(d, __import__("PyQt6.QtCore",
                                                   fromlist=["QRect"])
                                     .QRect(0, 0, 10, 10), "test")
        assert pat.cell_count == 2
        assert pat.width == 10 and pat.height == 10
        obj = pat.to_json()
        pat2 = Pattern.from_json(obj)
        assert pat2.cell_count == 2
        assert pat2.rel_cells()[(3, 2)] == (255, 0, 0)

    def test_transforms(self, qapp):
        cells = {(1, 1, 1): [[0, 0]], (2, 2, 2): [[2, 1]]}
        pat = Pattern("t", cells, width=3, height=2)
        cw = pat.rotate_cw()
        assert (cw.width, cw.height) == (2, 3)
        assert cw.cells[(1, 1, 1)] == [[1, 0]]  # (h-1-dy, dx)
        fl = pat.flip_h()
        assert fl.cells[(1, 1, 1)] == [[2, 0]]
        fv = pat.flip_v()
        assert fv.cells[(2, 2, 2)] == [[2, 0]]

    def test_library_crud(self, qapp, tmp_path):
        lib = PatternLibraryManager(str(tmp_path / "patterns"))
        lib.create_category("Flowers")
        cells = {(1, 1, 1): [[0, 0]]}
        pat = Pattern("Rose", cells, category="Flowers", width=1, height=1)
        entry = lib.add_pattern(pat, "Flowers")
        assert entry["name"] == "Rose"
        assert os.path.exists(os.path.join(lib.root, "Flowers",
                                           entry["file"]))
        # reload from disk
        lib2 = PatternLibraryManager(str(tmp_path / "patterns"))
        assert lib2.category_by_name("Flowers")["patterns"]
        cat = lib2.category_by_name("Flowers")
        loaded = lib2.load_pattern(cat, cat["patterns"][0])
        assert loaded.name == "Rose"
        # rename / move / delete
        lib2.rename_pattern(cat, cat["patterns"][0], "Tulip")
        cat2 = lib2.create_category("Trees")
        lib2.move_pattern(cat, cat["patterns"][0], cat2)
        assert not cat["patterns"] and cat2["patterns"][0]["name"] == "Tulip"
        lib2.delete_pattern(cat2, cat2["patterns"][0])
        assert not cat2["patterns"]
        lib2.delete_category(cat)
        assert lib2.category_by_name("Flowers") is None

    def test_default_names(self, qapp, tmp_path):
        lib = PatternLibraryManager(str(tmp_path / "pat2"))
        for _ in range(3):
            lib.add_pattern(Pattern("", {(1, 1, 1): [[0, 0]]}, 1, 1),
                            "Misc")
        names = [p["name"] for p in
                 lib.category_by_name("Misc")["patterns"]]
        assert names == ["Pattern_001", "Pattern_002", "Pattern_003"]

    def test_preview_png(self, qapp):
        pat = Pattern("t", {(1, 2, 3): [[0, 0]]}, width=2, height=2)
        data = pat.preview_png()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
