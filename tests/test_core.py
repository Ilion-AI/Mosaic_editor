# -*- coding: utf-8 -*-
"""Unit tests for the core model: MosaicData, history, commands (ТЗ 2, 5.9)."""
import pytest
from PyQt6.QtCore import QRect

from mosaic_editor.core.commands.cell_commands import (
    CanvasResizeCommand, CellsChangeCommand, GroupCommand, PaintCellCommand,
    PasteCommand)
from mosaic_editor.core.history import HistoryManager
from mosaic_editor.core.mosaic_data import MosaicData
from mosaic_editor.core.tools.base_tool import bresenham_line
from mosaic_editor.core.tools.draw_tools import FillTool  # noqa: F401 (import check)


@pytest.fixture
def data(qapp):
    return MosaicData(100, 80)


class TestMosaicData:
    def test_set_get(self, data):
        assert data.get_cell(1, 1) is None
        data.set_cell(1, 1, (255, 0, 0))
        assert data.get_cell(1, 1) == (255, 0, 0)
        data.set_cell(1, 1, None)
        assert data.get_cell(1, 1) is None

    def test_clamping(self, data):
        data.set_cell(-5, 3, (300, 0, 0))
        assert data.get_cell(-5, 3) is None  # out of bounds ignored
        data.set_cell(5, 5, (300, -2, 0))
        assert data.get_cell(5, 5) == (255, 0, 0)

    def test_counts(self, data):
        data.set_cell(0, 0, (1, 2, 3))
        data.set_cell(1, 0, (1, 2, 3))
        data.set_cell(2, 0, (9, 9, 9))
        assert data.color_count((1, 2, 3)) == 2
        assert data.total_cells() == 3
        assert data.used_colors() == {(1, 2, 3): 2, (9, 9, 9): 1}

    def test_bounds(self, data):
        assert data.bounds().isEmpty()
        data.set_cell(10, 20, (0, 0, 0))
        data.set_cell(30, 40, (0, 0, 0))
        assert data.bounds() == QRect(10, 20, 21, 21)

    def test_resize_drops_out_of_bounds(self, data):
        data.set_cell(95, 75, (1, 1, 1))
        removed = data.set_size(50, 50)
        assert data.width == 50 and data.height == 50
        assert data.get_cell(95, 75) is None
        assert removed == [(95, 75, (1, 1, 1), None)]

    def test_flood_region_same_color(self, data):
        for x in range(5):
            data.set_cell(x, 0, (1, 1, 1))
        data.set_cell(5, 0, (2, 2, 2))
        region = data.flood_region(0, 0)
        assert len(region) == 5

    def test_flood_region_empty(self, data):
        data.set_cell(3, 3, (5, 5, 5))
        region = data.flood_region(0, 0)
        assert len(region) == data.width * data.height - 1

    def test_flood_region_blocked_by_wall(self, data):
        for x in range(data.width):
            data.set_cell(x, 5, (0, 0, 0))
        data.set_cell(2, 2, (1, 1, 1))
        region = data.flood_region(0, 0)
        assert len(region) == data.width * 5 - 1


class TestBresenham:
    def test_horizontal(self):
        assert bresenham_line(0, 0, 3, 0) == [(0, 0), (1, 0), (2, 0), (3, 0)]

    def test_diagonal(self):
        assert bresenham_line(0, 0, 2, 2) == [(0, 0), (1, 1), (2, 2)]

    def test_steep(self):
        line = bresenham_line(0, 0, 1, 4)
        assert (0, 0) in line and (1, 4) in line
        assert len(line) == 5


class TestHistory:
    def test_undo_redo(self, data):
        h = HistoryManager()
        cmd = PaintCellCommand(data, 1, 1, (7, 7, 7))
        h.push(cmd)
        assert data.get_cell(1, 1) == (7, 7, 7)
        h.undo()
        assert data.get_cell(1, 1) is None
        h.redo()
        assert data.get_cell(1, 1) == (7, 7, 7)

    def test_depth_limit(self, data):
        h = HistoryManager(max_steps=3000)
        for i in range(3200):
            h.push(CellsChangeCommand(data, [(0, 0, (i, 0, 0),
                                              ((i + 1) % 256, 0, 0))]))
        assert len(h) <= 3000

    def test_redo_branch_cleared(self, data):
        h = HistoryManager()
        h.push(PaintCellCommand(data, 0, 0, (1, 1, 1)))
        h.push(PaintCellCommand(data, 1, 0, (2, 2, 2)))
        h.undo()
        assert h.can_redo()
        h.push(PaintCellCommand(data, 5, 5, (3, 3, 3)))
        assert not h.can_redo()
        h.undo()
        assert data.get_cell(1, 0) is None  # second paint was discarded


class TestCommands:
    def test_group_command(self, data):
        cmd = GroupCommand([
            PaintCellCommand(data, 0, 0, (1, 1, 1)),
            PaintCellCommand(data, 1, 1, (2, 2, 2)),
        ], name="group")
        cmd.redo()
        assert data.get_cell(0, 0) == (1, 1, 1)
        cmd.undo()
        assert data.get_cell(0, 0) is None
        assert data.get_cell(1, 1) is None

    def test_paste_overwrite_semantics(self, data):
        data.set_cell(0, 0, (9, 9, 9))
        cells = {(0, 0): (1, 1, 1), (1, 0): (2, 2, 2), (2, 0): None}
        # with overwrite=False painted targets are kept
        cmd = PasteCommand(data, cells, 0, 0, overwrite=False)
        assert cmd.conflicts() == 1
        cmd.redo()
        assert data.get_cell(0, 0) == (9, 9, 9)   # kept
        assert data.get_cell(1, 0) == (2, 2, 2)   # empty got painted
        assert data.get_cell(2, 0) is None        # transparent skipped
        cmd.undo()
        assert data.get_cell(0, 0) == (9, 9, 9)
        assert data.get_cell(1, 0) is None

        # with overwrite=True painted targets are replaced
        cmd2 = PasteCommand(data, cells, 0, 0, overwrite=True)
        assert cmd2.conflicts() == 1
        cmd2.redo()
        assert data.get_cell(0, 0) == (1, 1, 1)
        assert data.get_cell(2, 0) is None        # still transparent
        cmd2.undo()
        assert data.get_cell(0, 0) == (9, 9, 9)

    def test_paste_clip_out_of_bounds(self, data):
        cells = {(0, 0): (1, 1, 1), (5, 0): (2, 2, 2)}
        cmd = PasteCommand(data, cells, 98, 79, overwrite=True)
        cmd.redo()
        assert data.get_cell(98, 79) == (1, 1, 1)
        assert data.get_cell(103, 79) is None  # clipped

    def test_resize_undo_restores_cells(self, data):
        data.set_cell(95, 75, (4, 4, 4))
        h = HistoryManager()
        h.push(CanvasResizeCommand(data, 50, 50))
        assert data.width == 50 and data.get_cell(95, 75) is None
        h.undo()
        assert data.width == 100 and data.get_cell(95, 75) == (4, 4, 4)
