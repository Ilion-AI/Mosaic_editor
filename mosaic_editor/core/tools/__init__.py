# -*- coding: utf-8 -*-
"""Drawing tools package (Strategy pattern, ТЗ 7.2)."""
from ... import config
from .base_tool import BaseTool, bresenham_line
from .draw_tools import BrushTool, EraserTool, FillTool, LineTool, PipetteTool
from .select_tools import MoveTool, SelectTool

__all__ = [
    "BaseTool", "bresenham_line",
    "BrushTool", "EraserTool", "FillTool", "LineTool", "PipetteTool",
    "SelectTool", "MoveTool",
]


def create_tools(context):
    """Instantiate all standard tools for *context*."""
    return {
        config.TOOL_BRUSH: BrushTool(context),
        config.TOOL_ERASER: EraserTool(context),
        config.TOOL_FILL: FillTool(context),
        config.TOOL_PIPETTE: PipetteTool(context),
        config.TOOL_SELECT: SelectTool(context),
        config.TOOL_LINE: LineTool(context),
        config.TOOL_MOVE: MoveTool(context),
    }
