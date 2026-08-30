# -*- coding: utf-8 -*-
"""Exporter tests (ТЗ 5.11)."""
import os

import pytest

from mosaic_editor import config
from mosaic_editor.core.export import (ExportOptions, estimate_file_size,
                                       export_resolution, render, save_image)
from mosaic_editor.core.project import Project


@pytest.fixture
def project(qapp):
    p = Project()
    p.data.set_size(30, 20)
    p.data.set_cell(0, 0, (255, 0, 0))
    p.data.set_cell(1, 1, (255, 0, 0))
    p.data.set_cell(5, 5, (0, 0, 255))
    p.palette.add((255, 0, 0), "Red", "DMC-321")
    p.palette.add((0, 0, 255), "Blue", "DMC-791")
    return p


def test_resolution(project):
    opt = ExportOptions(cell_px=10, numbers=True, legend=True)
    w, h = export_resolution(project, opt)
    assert w >= 30 * 10 and h > 20 * 10  # margins added


def test_render_basic(project):
    opt = ExportOptions(cell_px=8, grid=False, bold=False, numbers=False,
                        symbols=False, legend=False)
    img = render(project, opt)
    assert img.width() == 30 * 8 and img.height() == 20 * 8
    # painted cells are red / blue
    assert img.pixelColor(4, 4).red() == 255
    assert img.pixelColor(44, 44).blue() == 255
    # empty cells are white
    assert img.pixelColor(100, 100).value() > 0


def test_render_grid_lines(project):
    opt = ExportOptions(cell_px=8, grid=True, bold=True, numbers=False,
                        symbols=False, legend=False)
    img = render(project, opt)
    # grid line at x=0..: black-ish pixel on the border of cell 1
    color = img.pixelColor(8, 4)
    assert color.red() < 250  # grid drawn


def test_render_symbols(project):
    opt = ExportOptions(cell_px=20, grid=False, bold=False, numbers=False,
                        symbols=True, legend=False)
    project.grid.show_symbols = True
    img = render(project, opt)
    # a black glyph is drawn somewhere inside cell (0,0)
    dark = 0
    for yy in range(2, 18):
        for xx in range(2, 18):
            c = img.pixelColor(xx, yy)
            if c.red() < 100 and c.green() < 100 and c.blue() < 100:
                dark += 1
    assert dark > 0


def test_render_legend(project):
    opt = ExportOptions(cell_px=8, grid=False, bold=False, numbers=False,
                        symbols=False, legend=True)
    img = render(project, opt)
    assert img.height() > 20 * 8  # legend strip added


def test_estimate_and_save(project, tmp_path):
    opt = ExportOptions(cell_px=4)
    text = estimate_file_size(project, opt)
    assert "B" in text
    img = render(project, opt)
    path = save_image(img, str(tmp_path / "out"), "PNG")
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0
    path_jpg = save_image(img, str(tmp_path / "out2"), "JPG")
    assert path_jpg.endswith(".jpg")


def test_too_large_guard(project):
    opt = ExportOptions(cell_px=2000)  # 30*2000 x 20*2000 ≫ 64 MPix cap
    with pytest.raises(ValueError):
        render(project, opt)
