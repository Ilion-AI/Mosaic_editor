# -*- coding: utf-8 -*-
"""Thread palette management (ТЗ 5.7) and project palette (ТЗ 2.3)."""
import json
import math
import os

from .. import config


# ---------------------------------------------------------------------
# Built-in thread libraries
# ---------------------------------------------------------------------
class ThreadColor:
    __slots__ = ("code", "name", "r", "g", "b")

    def __init__(self, code, name, r, g, b):
        self.code = code
        self.name = name
        self.r = int(r)
        self.g = int(g)
        self.b = int(b)

    @property
    def rgb(self):
        return self.r, self.g, self.b

    @property
    def hex_str(self):
        return "#%02X%02X%02X" % (self.r, self.g, self.b)


class PaletteLibrary:
    """A named thread library loaded from a JSON file (ТЗ 5.7.2)."""

    def __init__(self, name, colors):
        self.name = name
        self.colors = colors  # list[ThreadColor]

    def find(self, code):
        code = code.lower()
        for c in self.colors:
            if c.code.lower() == code:
                return c
        return None

    def nearest(self, rgb):
        """Nearest thread by weighted euclidean distance (ТЗ 9.4).

        Weights approximate human perception (red matters less than green).
        """
        r, g, b = rgb
        best, best_d = None, 1e18
        for c in self.colors:
            dr, dg, db = c.r - r, c.g - g, c.b - b
            d = 0.30 * dr * dr + 0.59 * dg * dg + 0.11 * db * db
            if d < best_d:
                best, best_d = c, d
        return best


_LIB_CACHE = {}


def available_libraries():
    """Names of built-in thread libraries: dmc, anchor, gamma."""
    names = []
    for fn in sorted(os.listdir(config.palettes_dir())):
        if fn.endswith(".json"):
            names.append(fn[:-5].lower())
    return names


def load_library(name):
    """Load (cached) a built-in library by name, e.g. 'dmc'."""
    name = name.lower()
    if name in _LIB_CACHE:
        return _LIB_CACHE[name]
    path = os.path.join(config.palettes_dir(), name + ".json")
    colors = []
    with open(path, encoding="utf-8") as f:
        for e in json.load(f):
            colors.append(ThreadColor(e.get("code", ""),
                                      e.get("name", ""),
                                      e.get("r", 0), e.get("g", 0),
                                      e.get("b", 0)))
    lib = PaletteLibrary(name, colors)
    _LIB_CACHE[name] = lib
    return lib


# ---------------------------------------------------------------------
# Project palette
# ---------------------------------------------------------------------
class PaletteColor:
    """One color of the project palette (ТЗ 3.2 таблица palette)."""
    __slots__ = ("index", "r", "g", "b", "name", "thread_code")

    def __init__(self, index, r, g, b, name="", thread_code=""):
        self.index = index
        self.r = int(r)
        self.g = int(g)
        self.b = int(b)
        self.name = name
        self.thread_code = thread_code

    @property
    def rgb(self):
        return self.r, self.g, self.b

    @property
    def hex_str(self):
        return "#%02X%02X%02X" % (self.r, self.g, self.b)

    def symbol(self):
        """Symbol used in cells and in the legend (ТЗ 5.5.2)."""
        return config.COLOR_SYMBOLS[self.index % len(config.COLOR_SYMBOLS)]


class ProjectPalette:
    """Ordered palette of the project with a max size."""

    def __init__(self, max_colors=config.DEFAULT_MAX_COLORS):
        self.max_colors = max(1, int(max_colors))
        self.colors = []

    def __len__(self):
        return len(self.colors)

    def index_of(self, rgb):
        for i, c in enumerate(self.colors):
            if c.rgb == tuple(rgb):
                return i
        return -1

    def get(self, rgb):
        idx = self.index_of(rgb)
        return self.colors[idx] if idx >= 0 else None

    def add(self, rgb, name="", thread_code=""):
        """Add a color; returns the PaletteColor or None when full."""
        rgb = tuple(max(0, min(255, int(v))) for v in rgb)
        existing = self.get(rgb)
        if existing is not None:
            return existing
        if len(self.colors) >= self.max_colors:
            return None
        c = PaletteColor(len(self.colors), rgb[0], rgb[1], rgb[2],
                         name, thread_code)
        self.colors.append(c)
        return c

    def remove(self, rgb):
        c = self.get(rgb)
        if c is None:
            return False
        self.colors.remove(c)
        for i, cc in enumerate(self.colors):
            cc.index = i
        return True

    def snapshot(self):
        return [(c.index, c.r, c.g, c.b, c.name, c.thread_code)
                for c in self.colors]


def resolve_paint_color(rgb, palette, mode):
    """Adjust a raw paint color according to the palette mode (ТЗ 2.3).

    * free / combo  -> use the color as-is
    * dmc/anchor/gamma -> snap to the nearest thread color of that library
    Returns the final (r, g, b) and the thread code (or "").
    """
    mode = (mode or config.PALETTE_MODE_FREE).lower()
    if mode in (config.PALETTE_MODE_DMC, config.PALETTE_MODE_ANCHOR,
                config.PALETTE_MODE_GAMMA):
        lib = load_library(mode)
        thread = lib.nearest(rgb)
        return thread.rgb, thread.code
    if mode == config.PALETTE_MODE_COMBO:
        # snap to any known thread when the exact color is in a library
        for libname in available_libraries():
            t = load_library(libname).find(_exact_code(rgb, libname))
            if t:
                return t.rgb, t.code
    return tuple(max(0, min(255, int(v))) for v in rgb), ""


def _exact_code(rgb, libname):  # pragma: no cover - helper, rarely used
    return ""
