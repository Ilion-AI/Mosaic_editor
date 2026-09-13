#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate application and toolbar icons into resources/ (PIL-drawn)."""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "mosaic_editor", "resources")
ICONS = os.path.join(RES, "icons")

FG = "#3B3B3B"      # main glyph color
ACC = "#1E88E5"     # accent
RED = "#E53935"
YEL = "#FDD835"
GRN = "#43A047"
GRAY = "#9E9E9E"
LGRAY = "#D9D9D9"

S = 64              # canvas (icons are used at 16-32 px, hi-dpi safe)
P = 6               # padding


def canvas():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def save(img, name):
    os.makedirs(ICONS, exist_ok=True)
    img.save(os.path.join(ICONS, name + ".png"))


def page(draw, x0=P, y0=P, x1=S - P - 10, y1=S - P, fold=10):
    draw.polygon([(x0, y0), (x1 - fold, y0), (x1, y0 + fold),
                  (x1, y1), (x0, y1)], outline=FG, width=4,
                 fill="white")
    draw.line([(x1 - fold, y0), (x1 - fold, y0 + fold),
               (x1, y0 + fold)], fill=FG, width=4)


def icon_new():
    img, d = canvas()
    page(d)
    d.rectangle([38, 36, 58, 56], fill=GRN)
    d.line([48, 40, 48, 52], fill="white", width=4)
    d.line([42, 46, 54, 46], fill="white", width=4)
    return img


def icon_open():
    img, d = canvas()
    d.polygon([(P, S - P), (P, 18), (24, 18), (30, 26), (S - P, 26),
               (S - P, S - P)], fill=YEL, outline=FG, width=3)
    d.polygon([(P + 6, 34), (S - 4, 34), (S - 12, S - P), (P - 2, S - P)],
              fill="#FFE082", outline=FG, width=3)
    return img


def icon_save():
    img, d = canvas()
    d.rounded_rectangle([P, P, S - P, S - P], 6, fill=ACC)
    d.rectangle([18, P + 3, 46, 24], fill="white")
    d.rectangle([24, P + 6, 30, 21], fill=ACC)
    d.rectangle([14, 32, S - 14, S - P - 3], fill="white")
    d.rectangle([18, 36, 44, S - P - 6], fill="#E3F2FD")
    return img


def arrow_curve(draw, flip=False):
    # undo/redo curved arrow
    if not flip:
        draw.arc([12, 16, 52, 54], start=270, end=180, fill=FG, width=5)
        draw.polygon([(8, 26), (24, 18), (22, 36)], fill=FG)
    else:
        draw.arc([12, 16, 52, 54], start=270, end=360, fill=FG, width=5)
        draw.polygon([(56, 26), (40, 18), (42, 36)], fill=FG)


def icon_undo():
    img, d = canvas()
    arrow_curve(d, flip=False)
    return img


def icon_redo():
    img, d = canvas()
    arrow_curve(d, flip=True)
    return img


def icon_brush():
    img, d = canvas()
    d.line([16, 48, 40, 24], fill="#8D6E63", width=7)
    d.line([38, 22, 48, 12], fill=FG, width=7)
    d.ellipse([10, 44, 24, 58], fill=ACC)
    return img


def icon_eraser():
    img, d = canvas()
    d.polygon([(12, 44), (34, 22), (52, 40), (30, 62)], fill="#FF8A80",
              outline=FG, width=3)
    d.polygon([(12, 44), (22, 34), (40, 52), (30, 62)], fill=LGRAY)
    d.rectangle([10, 54, 54, 58], fill=LGRAY)
    return img


def icon_fill():
    img, d = canvas()
    d.polygon([(30, 8), (52, 30), (34, 48), (12, 26)], fill=YEL,
              outline=FG, width=3)
    d.polygon([(30, 14), (46, 30), (34, 42), (18, 26)], fill="#FFF59D")
    d.polygon([(50, 42), (58, 54), (50, 60), (42, 54)], fill=ACC)
    return img


def icon_pipette():
    img, d = canvas()
    d.line([14, 50, 34, 30], fill="#8D6E63", width=8)
    d.polygon([(32, 28), (44, 12), (52, 20), (36, 32)], fill=GRAY,
              outline=FG, width=2)
    d.ellipse([10, 46, 22, 58], fill=ACC)
    return img


def icon_select():
    img, d = canvas()
    # dashed rectangle
    step = 10
    for x in range(P, S - P, step):
        d.line([x, P, min(x + 6, S - P), P], fill=FG, width=4)
        d.line([x, S - P, min(x + 6, S - P), S - P], fill=FG, width=4)
    for y in range(P, S - P, step):
        d.line([P, y, P, min(y + 6, S - P)], fill=FG, width=4)
        d.line([S - P, y, S - P, min(y + 6, S - P)], fill=FG, width=4)
    d.rectangle([26, 26, 40, 40], fill=ACC)
    return img


def icon_line():
    img, d = canvas()
    d.line([12, 52, 52, 12], fill=RED, width=7)
    d.ellipse([6, 46, 20, 60], fill=FG)
    d.ellipse([44, 4, 58, 18], fill=FG)
    return img


def icon_move():
    img, d = canvas()
    c = S // 2
    d.line([c, 10, c, S - 10], fill=FG, width=5)
    d.line([10, c, S - 10, c], fill=FG, width=5)
    d.polygon([(c, 4), (c - 7, 14), (c + 7, 14)], fill=FG)
    d.polygon([(c, S - 4), (c - 7, S - 14), (c + 7, S - 14)], fill=FG)
    d.polygon([(4, c), (14, c - 7), (14, c + 7)], fill=FG)
    d.polygon([(S - 4, c), (S - 14, c - 7), (S - 14, c + 7)], fill=FG)
    return img


def icon_pick_color():
    img, d = canvas()
    d.ellipse([10, 10, 40, 40], fill=RED)
    d.rectangle([10, 10, 24, 24], fill=GRN)
    d.rectangle([10, 26, 24, 40], fill=YEL)
    d.rectangle([26, 10, 40, 24], fill=YEL)
    d.rectangle([26, 26, 40, 40], fill=ACC)
    d.line([40, 24, 54, 10], fill=FG, width=5)
    return img


def main():
    import io
    from PyQt6.QtCore import QBuffer, QIODevice
    app_icon = Image.open(os.path.join(RES, "icon_src.png")).convert("RGBA")

    # ICO with multiple sizes
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                 (128, 128), (256, 256)]
    app_icon.resize((256, 256), Image.LANCZOS).save(
        os.path.join(RES, "icon.ico"), sizes=ico_sizes)
    app_icon.resize((256, 256), Image.LANCZOS).save(
        os.path.join(RES, "icon.png"))

    tools = {
        "new": icon_new, "open": icon_open, "save": icon_save,
        "undo": icon_undo, "redo": icon_redo,
        "brush": icon_brush, "eraser": icon_eraser, "fill": icon_fill,
        "pipette": icon_pipette, "select": icon_select,
        "line": icon_line, "move": icon_move,
        "pick": icon_pick_color,
    }
    for name, fn in tools.items():
        save(fn(), name)
        print("icon:", name)
    # "pick_color" action uses the 'pick' icon; alias
    img = Image.open(os.path.join(ICONS, "pick.png"))
    img.save(os.path.join(ICONS, "line_pick.png"))  # keep folder populated
    os.remove(os.path.join(ICONS, "line_pick.png"))
    print("done ->", ICONS)


if __name__ == "__main__":
    main()
