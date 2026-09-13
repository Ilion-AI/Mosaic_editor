# -*- coding: utf-8 -*-
"""Pattern model and user pattern library (ТЗ 2.4, 5.6, 9.1, 9.2)."""
import io
import json
import os
import shutil
import datetime

import numpy as np
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QImage

from .. import config

PATTERN_VERSION = "1.0"


def _now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


class Pattern:
    """A saved fragment of a mosaic (ТЗ 2.4)."""

    def __init__(self, name, cells, category="", width=0, height=0,
                 created_at=None, modified_at=None):
        self.name = name
        self.category = category
        self.cells = cells  # dict[(r,g,b)] -> list[(dx, dy)]
        self.width = int(width)
        self.height = int(height)
        self.created_at = created_at or _now_iso()
        self.modified_at = modified_at or _now_iso()

    # ------------------------------------------------------------------
    @classmethod
    def from_selection(cls, data, rect, name, category=""):
        """Collect painted cells of *rect* into a new pattern (ТЗ 5.6.1)."""
        rect = rect.intersected(QRect(0, 0, data.width, data.height))
        cells = {}
        for y in range(rect.top(), rect.bottom() + 1):
            for x in range(rect.left(), rect.right() + 1):
                color = data.get_cell(x, y)
                if color is None:
                    continue
                cells.setdefault(color, []).append(
                    [x - rect.left(), y - rect.top()])
        return cls(name, cells, category, rect.width(), rect.height())

    # ------------------------------------------------------------------
    @property
    def cell_count(self):
        return sum(len(v) for v in self.cells.values())

    def rel_cells(self):
        """dict[(dx, dy)] -> color."""
        out = {}
        for color, pts in self.cells.items():
            for (dx, dy) in pts:
                out[(int(dx), int(dy))] = color
        return out

    # -- transforms (ТЗ 5.6.3г) ----------------------------------------
    def _transformed(self, w, h, fn):
        cells = {}
        for color, pts in self.cells.items():
            cells[color] = [list(fn(dx, dy)) for (dx, dy) in pts]
        return Pattern(self.name, cells, self.category, w, h,
                       self.created_at, _now_iso())

    def rotate_cw(self):
        return self._transformed(self.height, self.width,
                                 lambda dx, dy: (self.height - 1 - dy, dx))

    def rotate_ccw(self):
        return self._transformed(self.height, self.width,
                                 lambda dx, dy: (dy, self.width - 1 - dx))

    def flip_h(self):
        return self._transformed(self.width, self.height,
                                 lambda dx, dy: (self.width - 1 - dx, dy))

    def flip_v(self):
        return self._transformed(self.width, self.height,
                                 lambda dx, dy: (dx, self.height - 1 - dy))

    # ------------------------------------------------------------------
    def to_json(self):
        return {
            "version": PATTERN_VERSION,
            "name": self.name,
            "category": self.category,
            "width": self.width,
            "height": self.height,
            "cell_count": self.cell_count,
            "cells": {"%d,%d,%d" % tuple(color): pts
                      for color, pts in self.cells.items()},
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }

    @classmethod
    def from_json(cls, obj, category=""):
        cells = {}
        for key, pts in obj.get("cells", {}).items():
            r, g, b = (int(v) for v in key.split(",")[:3])
            cells[(r, g, b)] = [[int(dx), int(dy)] for dx, dy in pts]
        return cls(name=str(obj.get("name", "pattern")),
                   cells=cells,
                   category=str(obj.get("category", category)),
                   width=int(obj.get("width", 1)),
                   height=int(obj.get("height", 1)),
                   created_at=obj.get("created_at"),
                   modified_at=obj.get("modified_at"))

    # ------------------------------------------------------------------
    def render_image(self, cell_px=8, max_side=800):
        """Render the pattern to a QImage (for previews)."""
        w = max(1, self.width) * cell_px
        h = max(1, self.height) * cell_px
        if max(w, h) > max_side:
            k = max_side / max(w, h)
            w, h = max(1, int(w * k)), max(1, int(h * k))
        arr = np.full((h, w, 3), 255, dtype=np.uint8)
        k = min(w / max(1, self.width), h / max(1, self.height))
        cell = max(1, int(k))
        for color, pts in self.cells.items():
            for (dx, dy) in pts:
                x0 = int(dx * k)
                y0 = int(dy * k)
                arr[y0:y0 + cell, x0:x0 + cell] = color
        img = QImage(arr.data, w, h, 3 * w, QImage.Format.Format_RGB888)
        return img.copy()

    def preview_png(self, cell_px=8, max_side=800):
        img = self.render_image(cell_px, max_side)
        from PyQt6.QtCore import QBuffer, QIODevice
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        data = bytes(buf.data())
        buf.close()
        return data


# ---------------------------------------------------------------------
# Library on disk: patterns/<folder>/<id>.json + previews (ТЗ 5.6.2, 9.2)
# ---------------------------------------------------------------------
class PatternLibraryManager:
    """Manages the user pattern library folder and its index."""

    def __init__(self, root=None):
        self.root = root or config.default_patterns_dir()
        self.index = {"version": PATTERN_VERSION, "categories": [],
                      "next_id": 1}
        try:
            os.makedirs(self.root, exist_ok=True)
        except OSError:
            # e.g. exe launched from a read-only location (Program Files):
            # keep the library in the per-user application data folder
            self.root = os.path.join(config.appdata_dir(), "patterns")
            os.makedirs(self.root, exist_ok=True)
        self.load()

    # -- paths ----------------------------------------------------------
    def _index_path(self):
        return os.path.join(self.root, "library.json")

    def _cat_folder(self, cat):
        return os.path.join(self.root, cat["folder"])

    # -- persistence ------------------------------------------------------
    def load(self):
        try:
            with open(self._index_path(), encoding="utf-8") as f:
                self.index = json.load(f)
        except (OSError, ValueError):
            self.index = {"version": PATTERN_VERSION, "categories": [],
                          "next_id": 1}
        if "categories" not in self.index:
            self.index["categories"] = []
        self.save()

    def save(self):
        os.makedirs(self.root, exist_ok=True)
        with open(self._index_path(), "w", encoding="utf-8") as f:
            json.dump(self.index, f, ensure_ascii=False, indent=1)

    # -- categories ------------------------------------------------------
    def categories(self):
        return self.index["categories"]

    def category_by_name(self, name):
        for c in self.index["categories"]:
            if c["name"] == name:
                return c
        return None

    @staticmethod
    def _slugify(name):
        """Readable folder name from a category name."""
        ok = [c if (c.isalnum() or c in "-_ ") else "_" for c in name]
        slug = "".join(ok).strip().replace(" ", "_")[:40]
        return slug or "cat"

    def create_category(self, name):
        existing = self.category_by_name(name)
        if existing:
            return existing
        base = self._slugify(name)
        folder = base
        n = 1
        while os.path.exists(os.path.join(self.root, folder)):
            n += 1
            folder = "%s_%d" % (base, n)
        os.makedirs(os.path.join(self.root, folder), exist_ok=True)
        cat = {"name": name, "folder": folder, "patterns": []}
        self.index["categories"].append(cat)
        self.save()
        return cat

    def rename_category(self, cat, new_name):
        if self.category_by_name(new_name):
            return False
        cat["name"] = new_name
        for p in cat["patterns"]:
            self._update_pattern_file(cat, p)
        self.save()
        return True

    def delete_category(self, cat):
        shutil.rmtree(self._cat_folder(cat), ignore_errors=True)
        self.index["categories"].remove(cat)
        self.save()

    # -- patterns --------------------------------------------------------
    def add_pattern(self, pattern, category_name,
                    default_name_template="Pattern_{n:03d}"):
        """Save a Pattern into the library; returns the index entry."""
        cat = self.category_by_name(category_name)
        if cat is None:
            cat = self.create_category(category_name)
        taken = {p["name"] for p in cat["patterns"]}
        if not pattern.name:
            # default names: Pattern_001, Pattern_002... (ТЗ 5.6.4)
            n = 1
            while default_name_template.format(n=n) in taken:
                n += 1
            pattern.name = default_name_template.format(n=n)
        elif pattern.name in taken:
            # make duplicates unique
            n = 2
            while "%s_%d" % (pattern.name, n) in taken:
                n += 1
            pattern.name = "%s_%d" % (pattern.name, n)
        pid = "pat_%04d" % self.index.get("next_id", 1)
        self.index["next_id"] = self.index.get("next_id", 1) + 1
        base = pid
        pattern.category = cat["name"]
        obj = pattern.to_json()
        with open(os.path.join(self._cat_folder(cat), base + ".json"),
                  "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        png = pattern.preview_png()
        preview_name = base + "_preview.png"
        with open(os.path.join(self._cat_folder(cat), preview_name),
                  "wb") as f:
            f.write(png)
        entry = {"id": pid, "name": pattern.name, "file": base + ".json",
                 "preview": preview_name, "cell_count": pattern.cell_count,
                 "width": pattern.width, "height": pattern.height}
        cat["patterns"].append(entry)
        self.save()
        return entry

    def _update_pattern_file(self, cat, entry):
        path = os.path.join(self._cat_folder(cat), entry["file"])
        try:
            with open(path, encoding="utf-8") as f:
                obj = json.load(f)
            obj["name"] = entry["name"]
            obj["category"] = cat["name"]
            obj["modified_at"] = _now_iso()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
        except (OSError, ValueError):
            pass

    def rename_pattern(self, cat, entry, new_name):
        entry["name"] = new_name
        self._update_pattern_file(cat, entry)
        self.save()

    def delete_pattern(self, cat, entry):
        for suffix in ("", "_preview.png"):
            base = entry["file"]
            if suffix:
                base = base[:-5] + suffix
            try:
                os.remove(os.path.join(self._cat_folder(cat), base))
            except OSError:
                pass
        cat["patterns"].remove(entry)
        self.save()

    def move_pattern(self, src_cat, entry, dst_cat):
        if src_cat is dst_cat:
            return
        for suffix in (entry["file"], entry["preview"]):
            try:
                shutil.move(os.path.join(self._cat_folder(src_cat), suffix),
                            os.path.join(self._cat_folder(dst_cat), suffix))
            except (OSError, shutil.Error):
                pass
        src_cat["patterns"].remove(entry)
        dst_cat["patterns"].append(entry)
        self._update_pattern_file(dst_cat, entry)
        self.save()

    def pattern_path(self, cat, entry):
        return os.path.join(self._cat_folder(cat), entry["file"])

    def preview_path(self, cat, entry):
        return os.path.join(self._cat_folder(cat), entry["preview"])

    def load_pattern(self, cat, entry):
        with open(self.pattern_path(cat, entry), encoding="utf-8") as f:
            return Pattern.from_json(json.load(f), category=cat["name"])

    def import_file(self, path, category_name):
        """Import a pattern JSON from a file (ТЗ 5.6.4)."""
        with open(path, encoding="utf-8") as f:
            pattern = Pattern.from_json(json.load(f))
        pattern.name = os.path.splitext(os.path.basename(path))[0]
        return self.add_pattern(pattern, category_name)
