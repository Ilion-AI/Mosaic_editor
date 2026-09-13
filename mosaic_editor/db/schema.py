# -*- coding: utf-8 -*-
"""SQLite schema of the .mosaic project file (ТЗ 3.2)."""

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS project_meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS cells (
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    r INTEGER NOT NULL,
    g INTEGER NOT NULL,
    b INTEGER NOT NULL,
    PRIMARY KEY (x, y)
);

CREATE INDEX IF NOT EXISTS idx_color ON cells(r, g, b);

CREATE TABLE IF NOT EXISTS reference_image (
    id         INTEGER PRIMARY KEY CHECK (id = 1),
    image_data BLOB,
    opacity    REAL,
    filename   TEXT,
    scale_mode TEXT
);

CREATE TABLE IF NOT EXISTS grid_settings (
    id                INTEGER PRIMARY KEY CHECK (id = 1),
    visible           INTEGER,
    color             TEXT,
    thickness         REAL,
    opacity           REAL,
    bold_every_n      INTEGER,
    bold_thickness    REAL,
    show_numbers      INTEGER,
    show_center_lines INTEGER,
    center_line_color TEXT
);

CREATE TABLE IF NOT EXISTS palette (
    color_index INTEGER PRIMARY KEY,
    r           INTEGER,
    g           INTEGER,
    b           INTEGER,
    name        TEXT,
    thread_code TEXT
);
"""


def init_schema(conn):
    """Create all tables if they do not exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()
