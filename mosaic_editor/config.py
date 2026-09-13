# -*- coding: utf-8 -*-
"""Global constants, paths and application settings for Mosaic Editor."""
import os
import sys

# ----------------------------------------------------------------------------
# Application identity
# ----------------------------------------------------------------------------
APP_NAME = "Mosaic Editor"
APP_ID = "MosaicEditor"
ORG_NAME = "MosaicEditor"
APP_VERSION = "1.0.0"

# ----------------------------------------------------------------------------
# Canvas limits (see ТЗ 2.2, 8.4)
# ----------------------------------------------------------------------------
MIN_CANVAS_SIZE = 10          # min canvas side, cells
MAX_CANVAS_SIZE = 3000        # max canvas side, cells
MAX_TOTAL_CELLS = 9_000_000   # 3000 x 3000

# ----------------------------------------------------------------------------
# Zoom (cell size on screen, px).  See ТЗ 2.2 and 8.4
# ----------------------------------------------------------------------------
MIN_ZOOM = 2.0                # min cell size on screen, px
MAX_ZOOM = 1000.0             # max cell size on screen, px
DEFAULT_ZOOM = 20.0
ZOOM_STEP = 1.25
GRID_MIN_CELL_PX = 3          # below this cell size the grid is not drawn
SYMBOL_MIN_CELL_PX = 14       # cell symbols visible above this size

# ----------------------------------------------------------------------------
# History (ТЗ 5.9)
# ----------------------------------------------------------------------------
MAX_UNDO_STEPS = 3000

# ----------------------------------------------------------------------------
# Reference image (ТЗ 8.4)
# ----------------------------------------------------------------------------
MAX_REF_SIZE = 5000           # max reference image side, px

# ----------------------------------------------------------------------------
# Autosave defaults (ТЗ 5.10)
# ----------------------------------------------------------------------------
AUTOSAVE_ENABLED = True
AUTOSAVE_INTERVAL_SEC = 120
AUTOSAVE_INTERVAL_ACT = 30
AUTOSAVE_KEEP_FILES = 10

# ----------------------------------------------------------------------------
# Grid defaults (ТЗ 5.5)
# ----------------------------------------------------------------------------
GRID_VISIBLE_DEFAULT = True
GRID_COLOR_DEFAULT = "#000000"
GRID_THICKNESS_DEFAULT = 1.0
GRID_OPACITY_DEFAULT = 1.0
GRID_BOLD_EVERY_DEFAULT = 10
GRID_BOLD_THICKNESS_DEFAULT = 2.0
GRID_NUMBERS_DEFAULT = True
GRID_CENTER_LINES_DEFAULT = True
GRID_CENTER_COLOR_DEFAULT = "#FF0000"
GRID_SYMBOLS_DEFAULT = False

# ----------------------------------------------------------------------------
# Project defaults
# ----------------------------------------------------------------------------
DEFAULT_PROJECT_NAME = "Untitled"
DEFAULT_CANVAS_W = 100
DEFAULT_CANVAS_H = 100
DEFAULT_MAX_COLORS = 50
FILE_EXTENSION = ".mosaic"
FILE_FILTER = "Mosaic project (*.mosaic)"

RECENT_PROJECTS_MAX = 10

# Reference scale modes
REF_SCALE_ONE_TO_ONE = "one_to_one"   # 1 image pixel = 1 cell
REF_SCALE_FIT = "fit"                 # fit keeping aspect ratio
REF_SCALE_STRETCH = "stretch"         # stretch onto whole canvas

# Palette modes (ТЗ 2.3)
PALETTE_MODE_FREE = "free"
PALETTE_MODE_DMC = "dmc"
PALETTE_MODE_ANCHOR = "anchor"
PALETTE_MODE_GAMMA = "gamma"
PALETTE_MODE_COMBO = "combo"

# Tools (ТЗ 6)
TOOL_BRUSH = "brush"
TOOL_ERASER = "eraser"
TOOL_FILL = "fill"
TOOL_PIPETTE = "pipette"
TOOL_SELECT = "select"
TOOL_LINE = "line"
TOOL_MOVE = "move"

ACTIVE_TOOLS = (TOOL_BRUSH, TOOL_ERASER, TOOL_FILL, TOOL_PIPETTE,
                TOOL_SELECT, TOOL_LINE, TOOL_MOVE)

# Symbols assigned to palette colors (ТЗ 5.5.2)
COLOR_SYMBOLS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                 "abcdefghijklmnopqrstuvwxyz"
                 "0123456789+-*/=<>?!%&@$~^")

# ----------------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------------


def is_frozen() -> bool:
    """True when running from a PyInstaller bundle."""
    return getattr(sys, "frozen", False)


def app_dir() -> str:
    """Directory of the executable (frozen) or of the repository root (dev)."""
    # qa isolation: redirect ALL writable locations into the scenario workdir
    override = os.environ.get("MOSAIC_APP_DIR")
    if override:
        return override
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    # dev: <repo>/mosaic_editor/config.py -> <repo>
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bundle_dir() -> str:
    """Directory with bundled read-only resources (works frozen and in dev)."""
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            # The spec bundles resources under <_MEIPASS>/mosaic_editor to
            # mirror the dev tree layout (mosaic_editor/resources/...).
            p = os.path.join(meipass, "mosaic_editor")
            if os.path.isdir(p):
                return p
            return meipass
    return os.path.dirname(os.path.abspath(__file__))


def palettes_dir() -> str:
    return os.path.join(bundle_dir(), "resources", "palettes")


def icons_dir() -> str:
    return os.path.join(bundle_dir(), "resources", "icons")


def icon_path(name: str) -> str:
    """Path of a resource icon file (name without extension)."""
    for ext in (".png", ".ico"):
        p = os.path.join(icons_dir(), name + ext)
        if os.path.exists(p):
            return p
    p = os.path.join(bundle_dir(), "resources",
                     "icon.png" if name == "app" else name + ".png")
    return p


def app_icon_path() -> str:
    for name in ("icon.ico", "icon.png"):
        p = os.path.join(bundle_dir(), "resources", name)
        if os.path.exists(p):
            return p
    return ""


def appdata_dir() -> str:
    """Writable per-user application data directory."""
    # qa isolation override (harness points this at the scenario workdir)
    override = os.environ.get("MOSAIC_APPDATA")
    if override:
        return override
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_DATA_HOME",
                              os.path.expanduser("~/.local/share"))
    return os.path.join(base, APP_ID)


def autosave_dir() -> str:
    return os.path.join(appdata_dir(), "autosave")


def default_patterns_dir() -> str:
    """User pattern library directory (next to the executable)."""
    return os.path.join(app_dir(), "patterns")
