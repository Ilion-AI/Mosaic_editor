# -*- coding: utf-8 -*-
"""ProjectDB -- read/write of .mosaic project files (ТЗ 3).

All writes happen inside a single transaction (ACID, ТЗ 8.2).  A save first
writes to "<path>.tmp" and atomically replaces the target file so a crash
can never corrupt an existing project.
"""
import os
import sqlite3

from .schema import init_schema

from .. import config


class ProjectDB:
    """CRUD access to one .mosaic file."""

    def __init__(self, path):
        self.path = path

    # ------------------------------------------------------------------
    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.execute("PRAGMA synchronous=NORMAL")
        init_schema(conn)
        return conn

    # -- meta ------------------------------------------------------------
    def _write_meta(self, conn, meta):
        conn.execute("DELETE FROM project_meta")
        conn.executemany(
            "INSERT INTO project_meta(key, value) VALUES (?, ?)",
            [(str(k), str(v)) for k, v in meta.items()])

    @staticmethod
    def _read_meta(conn):
        rows = conn.execute("SELECT key, value FROM project_meta").fetchall()
        return {k: v for k, v in rows}

    # -- cells -------------------------------------------------------------
    @staticmethod
    def _write_cells(conn, cells):
        conn.execute("DELETE FROM cells")
        conn.executemany(
            "INSERT OR REPLACE INTO cells(x, y, r, g, b) "
            "VALUES (?, ?, ?, ?, ?)",
            ((x, y, c[0], c[1], c[2]) for (x, y), c in cells.items()))

    @staticmethod
    def _read_cells(conn):
        return {(x, y): (r, g, b)
                for x, y, r, g, b in conn.execute("SELECT x, y, r, g, b "
                                                  "FROM cells")}

    # -- reference ---------------------------------------------------------
    @staticmethod
    def _write_reference(conn, ref):
        conn.execute("DELETE FROM reference_image")
        if ref is None:
            return
        conn.execute(
            "INSERT INTO reference_image(id, image_data, opacity, filename, "
            "scale_mode) VALUES (1, ?, ?, ?, ?)",
            (ref["image_data"], ref["opacity"], ref["filename"],
             ref["scale_mode"]))

    @staticmethod
    def _read_reference(conn):
        row = conn.execute(
            "SELECT image_data, opacity, filename, scale_mode "
            "FROM reference_image WHERE id = 1").fetchone()
        if row is None or row[0] is None:
            return None
        return {"image_data": row[0], "opacity": row[1],
                "filename": row[2], "scale_mode": row[3]}

    # -- grid ----------------------------------------------------------------
    @staticmethod
    def _write_grid(conn, grid):
        conn.execute("DELETE FROM grid_settings")
        conn.execute(
            "INSERT INTO grid_settings(id, visible, color, thickness, "
            "opacity, bold_every_n, bold_thickness, show_numbers, "
            "show_center_lines, center_line_color) "
            "VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (grid["visible"], grid["color"], grid["thickness"],
             grid["opacity"], grid["bold_every_n"], grid["bold_thickness"],
             grid["show_numbers"], grid["show_center_lines"],
             grid["center_line_color"]))

    @staticmethod
    def _read_grid(conn):
        row = conn.execute(
            "SELECT visible, color, thickness, opacity, bold_every_n, "
            "bold_thickness, show_numbers, show_center_lines, "
            "center_line_color FROM grid_settings WHERE id = 1").fetchone()
        if row is None:
            return None
        keys = ("visible", "color", "thickness", "opacity", "bold_every_n",
                "bold_thickness", "show_numbers", "show_center_lines",
                "center_line_color")
        return dict(zip(keys, row))

    # -- palette ---------------------------------------------------------------
    @staticmethod
    def _write_palette(conn, palette):
        conn.execute("DELETE FROM palette")
        conn.executemany(
            "INSERT INTO palette(color_index, r, g, b, name, thread_code) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            palette)

    @staticmethod
    def _read_palette(conn):
        return conn.execute(
            "SELECT color_index, r, g, b, name, thread_code "
            "FROM palette ORDER BY color_index").fetchall()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def save(self, meta, cells, reference, grid, palette, tmp_path=None):
        """Write everything in one transaction.

        When *tmp_path* is given the DB is written there and atomically
        moved over ``self.path`` (used by autosave, ТЗ 8.1/8.2).
        """
        target = tmp_path or self.path
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        conn = sqlite3.connect(target)
        try:
            conn.execute("PRAGMA synchronous=OFF")
            init_schema(conn)
            conn.execute("BEGIN")
            self._write_meta(conn, meta)
            self._write_cells(conn, cells)
            self._write_reference(conn, reference)
            self._write_grid(conn, grid)
            self._write_palette(conn, palette)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        if tmp_path:
            os.replace(tmp_path, self.path)

    def load(self):
        """Read the whole project; raises sqlite3.Error on corruption."""
        if not os.path.exists(self.path):
            raise FileNotFoundError(self.path)
        conn = self.connect()
        try:
            return {
                "meta": self._read_meta(conn),
                "cells": self._read_cells(conn),
                "reference": self._read_reference(conn),
                "grid": self._read_grid(conn),
                "palette": self._read_palette(conn),
            }
        finally:
            conn.close()

    def save_snapshot(self, snapshot, tmp_path=None):
        """Save a pre-built snapshot dict (background autosave)."""
        self.save(snapshot["meta"], snapshot["cells"],
                  snapshot["reference"], snapshot["grid"],
                  snapshot["palette"], tmp_path=tmp_path)
