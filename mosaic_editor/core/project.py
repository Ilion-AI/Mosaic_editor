# -*- coding: utf-8 -*-
"""Project -- the single active project (ТЗ 2, 3; Singleton, ТЗ 7.4)."""
import datetime
import os

from PyQt6.QtCore import QObject, QPoint, QRect, pyqtSignal
from PyQt6.QtGui import QImage

from .. import config
from ..db.project_db import ProjectDB
from .autosave import AutoSaveManager
from .history import HistoryManager
from .mosaic_data import MosaicData
from .palette import ProjectPalette, load_library, available_libraries

_project_instance = None


def current_project():
    return _project_instance


def _iso_now():
    return datetime.datetime.now().isoformat(timespec="seconds")


class GridSettings:
    """Grid display settings (ТЗ 3.2 таблица grid_settings, 5.5)."""
    _FIELDS = ("visible", "color", "thickness", "opacity", "bold_every_n",
               "bold_thickness", "show_numbers", "show_center_lines",
               "center_line_color")

    def __init__(self):
        self.visible = config.GRID_VISIBLE_DEFAULT
        self.show_symbols = config.GRID_SYMBOLS_DEFAULT
        self.color = config.GRID_COLOR_DEFAULT
        self.thickness = config.GRID_THICKNESS_DEFAULT
        self.opacity = config.GRID_OPACITY_DEFAULT
        self.bold_every_n = config.GRID_BOLD_EVERY_DEFAULT
        self.bold_thickness = config.GRID_BOLD_THICKNESS_DEFAULT
        self.show_numbers = config.GRID_NUMBERS_DEFAULT
        self.show_center_lines = config.GRID_CENTER_LINES_DEFAULT
        self.center_line_color = config.GRID_CENTER_COLOR_DEFAULT

    def to_db(self):
        return {"visible": int(self.visible), "color": self.color,
                "thickness": float(self.thickness),
                "opacity": float(self.opacity),
                "bold_every_n": int(self.bold_every_n),
                "bold_thickness": float(self.bold_thickness),
                "show_numbers": int(self.show_numbers),
                "show_center_lines": int(self.show_center_lines),
                "center_line_color": self.center_line_color}

    @classmethod
    def from_db(cls, row):
        g = cls()
        if not row:
            return g
        for key, value in row.items():
            if hasattr(g, key):
                setattr(g, key, value)
        g.visible = bool(g.visible)
        g.show_numbers = bool(g.show_numbers)
        g.show_center_lines = bool(g.show_center_lines)
        return g


class ReferenceImage:
    """Reference underlay stored as PNG bytes inside the project (ТЗ 5.4)."""

    def __init__(self, image_data, opacity=0.5,
                 scale_mode=config.REF_SCALE_ONE_TO_ONE, filename=""):
        self.image_data = image_data      # PNG bytes
        self.opacity = float(opacity)
        self.scale_mode = scale_mode
        self.filename = filename
        self._qimage = None

    def qimage(self):
        if self._qimage is None:
            img = QImage.fromData(self.image_data, "PNG")
            self._qimage = img
        return self._qimage

    def target_rect(self, canvas_w, canvas_h):
        """Placement rectangle in cell coordinates (ТЗ 5.4.5)."""
        img = self.qimage()
        mode = self.scale_mode
        if img.isNull():
            return QRect(0, 0, canvas_w, canvas_h)
        if mode == config.REF_SCALE_STRETCH:
            return QRect(0, 0, canvas_w, canvas_h)
        if mode == config.REF_SCALE_FIT:
            k = min(canvas_w / img.width(), canvas_h / img.height())
            w = max(1, round(img.width() * k))
            h = max(1, round(img.height() * k))
            return QRect(0, 0, w, h)
        # one to one: 1 image pixel = 1 cell, centered
        x0 = max(0, (canvas_w - img.width()) // 2)
        y0 = max(0, (canvas_h - img.height()) // 2)
        return QRect(x0, y0, min(img.width(), canvas_w),
                     min(img.height(), canvas_h))

    def to_db(self):
        return {"image_data": self.image_data, "opacity": self.opacity,
                "filename": self.filename, "scale_mode": self.scale_mode}

    @classmethod
    def from_db(cls, row):
        if not row:
            return None
        return cls(row["image_data"], row["opacity"] or 0.5,
                   row["scale_mode"] or config.REF_SCALE_ONE_TO_ONE,
                   row["filename"] or "")

    @classmethod
    def from_file(cls, path, opacity=0.5,
                  scale_mode=config.REF_SCALE_ONE_TO_ONE):
        img = QImage(path)
        if img.isNull():
            return None
        # limit reference size (ТЗ 8.4)
        if img.width() > config.MAX_REF_SIZE or \
                img.height() > config.MAX_REF_SIZE:
            img = img.scaled(config.MAX_REF_SIZE, config.MAX_REF_SIZE,
                             Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
        from PyQt6.QtCore import QBuffer, QIODevice
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        data = bytes(buf.data())
        buf.close()
        return cls(data, opacity, scale_mode,
                   os.path.basename(path))


class Project(QObject):
    """The whole project state + persistence + history + autosave."""

    #: emitted after any user-visible project change
    modified_changed = pyqtSignal(bool)
    file_changed = pyqtSignal(str)
    palette_changed = pyqtSignal()
    grid_changed = pyqtSignal()
    reference_changed = pyqtSignal()
    canvas_changed = pyqtSignal(int, int)
    color_changed = pyqtSignal(object)   # (r, g, b)
    tool_changed = pyqtSignal(str)
    status_message = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.name = config.DEFAULT_PROJECT_NAME
        self.max_colors = config.DEFAULT_MAX_COLORS
        self.palette_mode = config.PALETTE_MODE_FREE
        self.language = "en"
        self.autosave_enabled = config.AUTOSAVE_ENABLED
        self.autosave_interval_sec = config.AUTOSAVE_INTERVAL_SEC
        self.autosave_interval_act = config.AUTOSAVE_INTERVAL_ACT
        self.created_at = _iso_now()
        self.modified_at = _iso_now()

        self.data = MosaicData()
        self.data.cells_changed.connect(self._on_cells_changed)
        self.palette = ProjectPalette(self.max_colors)
        self.grid = GridSettings()
        self.reference = None

        self.current_color = (0, 0, 0)
        self.active_tool = config.TOOL_BRUSH
        self.reference_visible = True

        self.file_path = None
        self._modified = False
        self._loading = False

        self.history = HistoryManager(parent=self)
        self.history.action_performed.connect(self._on_action)
        self.autosave = AutoSaveManager(self, parent=self)

        global _project_instance
        _project_instance = self

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------
    @property
    def modified(self):
        return self._modified

    def set_modified(self, value=True):
        if self._modified != value:
            self._modified = value
            self.modified_changed.emit(value)

    def _on_cells_changed(self, _rect):
        self.set_modified()

    def _on_action(self):
        self.set_modified()
        self.autosave.on_action()

    # ------------------------------------------------------------------
    # Colors / palette
    # ------------------------------------------------------------------
    def set_current_color(self, rgb):
        rgb = tuple(max(0, min(255, int(v))) for v in rgb)
        if rgb != self.current_color:
            self.current_color = rgb
            self.color_changed.emit(rgb)

    def symbol_map(self):
        """color -> symbol for palette colors (ТЗ 5.5.2)."""
        return {c.rgb: c.symbol() for c in self.palette.colors}

    def ensure_color_in_palette(self, rgb, thread_code=""):
        """Add *rgb* to the project palette when there is room."""
        if self.palette.get(rgb) is not None:
            return self.palette.get(rgb)
        if len(self.palette) >= self.palette.max_colors:
            return None
        c = self.palette.add(rgb, "", thread_code)
        if c is not None:
            self.palette_changed.emit()
        return c

    def resolve_color(self, rgb):
        """Snap *rgb* according to palette mode; returns (rgb, code)."""
        mode = (self.palette_mode or config.PALETTE_MODE_FREE).lower()
        if mode in (config.PALETTE_MODE_DMC, config.PALETTE_MODE_ANCHOR,
                    config.PALETTE_MODE_GAMMA):
            thread = load_library(mode).nearest(rgb)
            return thread.rgb, thread.code
        return tuple(max(0, min(255, int(v))) for v in rgb), ""

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    def execute_command(self, command, reexecute=True):
        """Run *command* through the history stack."""
        self.history.push(command, execute=reexecute)

    # ------------------------------------------------------------------
    # New / load / save
    # ------------------------------------------------------------------
    def new_project(self, name, width, height, max_colors,
                    palette_mode=config.PALETTE_MODE_FREE,
                    reference=None):
        self.name = name or config.DEFAULT_PROJECT_NAME
        self.max_colors = max(1, int(max_colors))
        self.palette_mode = palette_mode
        self.created_at = _iso_now()
        self.modified_at = _iso_now()
        self.data.set_size(width, height)
        self.data.clear()
        self.palette = ProjectPalette(self.max_colors)
        self.grid = GridSettings()
        self.reference = reference
        self.file_path = None
        self.history.clear()
        self.set_modified(True)
        self.canvas_changed.emit(self.data.width, self.data.height)
        self.palette_changed.emit()
        self.grid_changed.emit()
        self.reference_changed.emit()

    def meta_dict(self):
        return {
            "project_name": self.name,
            "canvas_width": self.data.width,
            "canvas_height": self.data.height,
            "max_colors": self.max_colors,
            "palette_mode": self.palette_mode,
            "language": self.language,
            "created_at": self.created_at,
            "modified_at": _iso_now(),
            "autosave_interval_sec": self.autosave_interval_sec,
            "autosave_interval_act": self.autosave_interval_act,
            "current_color_r": self.current_color[0],
            "current_color_g": self.current_color[1],
            "current_color_b": self.current_color[2],
            "active_tool": self.active_tool,
            "grid_symbols": int(getattr(self.grid, "show_symbols", False)),
            "reference_visible": int(self.reference_visible),
        }

    def _snapshot(self):
        ref = self.reference.to_db() if self.reference else None
        pal = [(c.index, c.r, c.g, c.b, c.name, c.thread_code)
               for c in self.palette.colors]
        return {
            "meta": self.meta_dict(),
            "cells": self.data.snapshot()["cells"],
            "reference": ref,
            "grid": self.grid.to_db(),
            "palette": pal,
        }

    def save(self, path=None):
        """Save to *path* or the current file; returns the path."""
        if path:
            self.file_path = path
        if not self.file_path:
            raise ValueError("no_file")
        snap = self._snapshot()
        db = ProjectDB(self.file_path)
        tmp = self.file_path + ".tmp"
        db.save_snapshot(snap, tmp_path=tmp)
        self.set_modified(False)
        self.modified_at = snap["meta"]["modified_at"]
        self.file_changed.emit(self.file_path)
        return self.file_path

    def load(self, path):
        data = ProjectDB(path).load()
        meta = data["meta"]
        self.name = meta.get("project_name", config.DEFAULT_PROJECT_NAME)
        self.max_colors = int(meta.get("max_colors",
                                       config.DEFAULT_MAX_COLORS))
        self.palette_mode = meta.get("palette_mode",
                                     config.PALETTE_MODE_FREE)
        self.language = meta.get("language", "en")
        self.created_at = meta.get("created_at", "")
        self.modified_at = meta.get("modified_at", "")
        self.autosave_interval_sec = int(
            meta.get("autosave_interval_sec", config.AUTOSAVE_INTERVAL_SEC))
        self.autosave_interval_act = int(
            meta.get("autosave_interval_act", config.AUTOSAVE_INTERVAL_ACT))
        try:
            color = (int(meta.get("current_color_r", 0)),
                     int(meta.get("current_color_g", 0)),
                     int(meta.get("current_color_b", 0)))
            self.current_color = color
        except (TypeError, ValueError):
            self.current_color = (0, 0, 0)
        self.active_tool = meta.get("active_tool", config.TOOL_BRUSH)
        self.grid.show_symbols = bool(
            int(meta.get("grid_symbols", 0) or 0))
        self.reference_visible = bool(
            int(meta.get("reference_visible", 1) or 0))

        self.file_path = path
        self.history.clear()
        self._loading = True
        try:
            w = int(meta.get("canvas_width", config.DEFAULT_CANVAS_W))
            h = int(meta.get("canvas_height", config.DEFAULT_CANVAS_H))
            self.data.set_size(w, h)
            self.data.clear()
            # bulk insert without per-cell signals
            for (x, y), color in data["cells"].items():
                self.data._raw_set(x, y, color)
            self.data.cells_changed.emit(QRect(0, 0, w, h))
            self.palette = ProjectPalette(self.max_colors)
            for (_i, r, g, b, name, code) in data["palette"]:
                self.palette.add((r, g, b), name, code)
            self.grid = GridSettings.from_db(data["grid"])
            self.reference = ReferenceImage.from_db(data["reference"])
        finally:
            self._loading = False
        self.set_modified(False)
        self.canvas_changed.emit(self.data.width, self.data.height)
        self.palette_changed.emit()
        self.grid_changed.emit()
        self.reference_changed.emit()
        self.color_changed.emit(self.current_color)
        self.file_changed.emit(self.file_path)
        return True

    # ------------------------------------------------------------------
    def symbol_for(self, rgb):  # pragma: no cover - small helper
        c = self.palette.get(rgb)
        return c.symbol() if c else "?"

    def autosave_settings_tuple(self):
        return (self.autosave_enabled, self.autosave_interval_sec,
                self.autosave_interval_act)
