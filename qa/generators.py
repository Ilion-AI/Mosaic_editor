# -*- coding: utf-8 -*-
"""Scenario generators.

* tree     -- hierarchical combination tree (prefix sharing DFS), the
              user-requested "дерево испытаний": every branch extends a
              parent prefix, so combinations of interactions are covered
              with O(fanout^depth) short scenarios instead of a full
              cartesian product.
* pairwise -- all-pairs coverage over interaction parameters (greedy).
* monkey   -- seeded weighted-random sequences with preconditions.
* journey  -- scripted realistic user workflows.
* replay   -- deterministic list loaded from a JSON file (shrinking).
"""
import itertools
import json
import random

from .actions import ACTIONS, WEIGHTED

# ---------------------------------------------------------------------


def weighted_choice(rng):
    total = sum(w for _n, w in WEIGHTED)
    r = rng.uniform(0, total)
    for name, w in WEIGHTED:
        r -= w
        if r <= 0:
            return name
    return WEIGHTED[-1][0]


def random_step(rng):
    return {"action": weighted_choice(rng), "params": {}}


# ---------------------------------------------------------------------
def gen_tree(seed, base=None, fanout=3, depth=3):
    """DFS over a combination tree; branch k of a node appends a distinct
    random action to the parent prefix.  Returns list of scenarios."""
    rng = random.Random(seed)
    base = base or ["project.new", "tool.brush", "paint.stroke"]
    scenarios = []

    def expand(prefix, d):
        if d == 0 or len(scenarios) > 400:
            scenarios.append(list(prefix))
            return
        seen = set()
        for _k in range(fanout):
            step = random_step(rng)
            key = step["action"]
            if key in seen:            # distinct branches per node
                continue
            seen.add(key)
            expand(prefix + [step], d - 1)
        if not seen:
            scenarios.append(list(prefix))

    expand([{"action": a, "params": {}} for a in base], depth)
    return scenarios


# ---------------------------------------------------------------------
PAIRWISE_DIMS = [
    # (dimension name, values -> list of scenario steps)
    ("tool", ["brush", "eraser", "fill", "pipette", "select", "line",
              "move"]),
    ("op", ["stroke", "fill", "line", "select_rect", "copy_paste",
            "delete_sel", "resize_canvas", "mutate_grid", "change_color",
            "pattern_save"]),
    ("dialogs", ["accept", "reject"]),
    ("view", ["none", "grid_off", "symbols_on", "docks_off"]),
    ("undo_after", ["yes", "no"]),
]

_TOOL_KEYS = {"brush": "tool.brush", "eraser": "tool.eraser",
              "fill": "tool.fill", "pipette": "tool.pipette",
              "select": "tool.select", "line": "tool.line",
              "move": "tool.move"}

_OP_STEPS = {
    "stroke": ["paint.stroke"],
    "fill": ["paint.fill"],
    "line": ["paint.line"],
    "select_rect": ["select.rect"],
    "copy_paste": ["select.rect", "edit.copy", "edit.paste",
                   "paste.transform", "paste.apply"],
    "delete_sel": ["select.rect", "edit.delete"],
    "resize_canvas": ["canvas.resize.random"],
    "mutate_grid": ["grid.mutate"],
    "change_color": ["color.set_rgb", "color.hex_edit"],
    "pattern_save": ["pattern.save_selection"],
}

_VIEW_STEPS = {
    "none": [],
    "grid_off": ["view.toggle_grid"],
    "symbols_on": ["view.toggle_symbols"],
    "docks_off": ["view.toggle_docks"],
}


def _pairwise_rows(dims):
    """Greedy all-pairs: each row covers the largest number of still
    uncovered pairs.  Returns list of tuples of value indexes."""
    pairs = set()
    for (a_vals, b_vals) in itertools.combinations(
            [d[1] for d in dims], 2):
        for ia in range(len(a_vals)):
            for ib in range(len(b_vals)):
                pairs.add((a_vals[ia], b_vals[ib]))
    # index pairs by dimension pair for bookkeeping
    from collections import defaultdict
    uncovered_by_dimpair = defaultdict(set)
    for (ai, bi) in itertools.combinations(range(len(dims)), 2):
        for va in dims[ai][1]:
            for vb in dims[bi][1]:
                uncovered_by_dimpair[(ai, bi)].add((va, vb))

    rows = []
    max_rows = 80
    while any(uncovered_by_dimpair.values()) and len(rows) < max_rows:
        # find the most frequent value across uncovered pairs
        best_row = None
        best_score = -1
        rng = random.Random(len(rows))
        for _ in range(60):
            row = tuple(rng.choice(d) for d in [d[1] for d in dims])
            score = 0
            for (ai, bi) in itertools.combinations(range(len(dims)), 2):
                pair = (row[ai], row[bi])
                if pair in uncovered_by_dimpair[(ai, bi)]:
                    score += 1
            if score > best_score:
                best_score, best_row = score, row
        rows.append(best_row)
        for (ai, bi) in itertools.combinations(range(len(dims)), 2):
            uncovered_by_dimpair[(ai, bi)].discard(
                (best_row[ai], best_row[bi]))
    return rows


def gen_pairwise(seed):
    rng = random.Random(seed)
    rows = _pairwise_rows(PAIRWISE_DIMS)
    scenarios = []
    for i, row in enumerate(rows):
        tool, op, dialog_mode, view, undo = row
        steps = [{"action": "project.new", "params": {}},
                 {"action": _TOOL_KEYS[tool], "params": {}}]
        steps += [{"action": a, "params": {}} for a in _OP_STEPS[op]]
        steps += [{"action": a, "params": {}} for a in _VIEW_STEPS[view]]
        if undo == "yes":
            steps += [{"action": "edit.undo", "params": {}},
                      {"action": "edit.redo", "params": {}}]
        scenarios.append(steps)
    return scenarios


# ---------------------------------------------------------------------
def gen_monkey(seed, steps=80):
    rng = random.Random(seed)
    out = []
    for _ in range(steps):
        out.append(random_step(rng))
    return out


# ---------------------------------------------------------------------
def _journey_artist():
    return (["project.new", "color.set_rgb", "tool.brush"] +
            ["paint.stroke"] * 4 +
            ["color.set_rgb", "paint.stroke", "paint.fill",
             "select.rect", "edit.copy", "edit.paste", "paste.apply",
             "project.save", "export.dialog", "project.open"])


def _journey_pattern():
    return ["project.new", "tool.brush", "paint.stroke", "select.rect",
            "pattern.save_selection", "pattern.insert",
            "paste.transform", "paste.transform", "paste.apply",
            "pattern.insert", "paste.nudge", "paste.nudge",
            "paste.apply", "pattern.reorganize", "project.save_as"]


def _journey_reference():
    return ["project.new", "ref.import", "ref.opacity_slider",
            "view.toggle_ref", "tool.brush", "paint.stroke",
            "project.new.from_image", "ref.opacity_slider",
            "export.random_options", "ref.remove",
            "grid.settings.dialog", "grid.mutate", "project.save"]


def _journey_undo():
    return (["project.new", "paint.stroke", "canvas.resize.random"] +
            ["paint.fill", "edit.undo"] * 2 +
            ["canvas.resize.random", "edit.undo", "edit.redo",
             "paint.line", "edit.undo", "edit.redo", "edit.redo",
             "select.all", "edit.delete", "edit.undo"] * 2 +
            ["project.save"])


def _journey_library():
    return ["project.new", "paint.stroke", "select.rect",
            "pattern.save_selection", "paint.stroke", "select.rect",
            "pattern.save_selection", "pattern.insert", "paste.apply",
            "pattern.reorganize", "pattern.import",
            "language.switch", "pattern.insert", "paste.apply",
            "language.switch", "project.save_as"]


def _journey_palette():
    return ["project.new", "color.dialog", "palette.add_current",
            "color.set_rgb", "palette.add_current", "paint.stroke",
            "palette.remove", "palette.manager", "paint.fill",
            "export.random_options", "project.save"]


def _journey_exit_chaos():
    return ["project.new", "paint.stroke", "edit.paste",
            "view.zoom_slider", "window.resize", "grid.mutate",
            "window.close"]


JOURNEYS = {
    "journey.artist": _journey_artist,
    "journey.pattern": _journey_pattern,
    "journey.reference": _journey_reference,
    "journey.undo": _journey_undo,
    "journey.library": _journey_library,
    "journey.palette": _journey_palette,
    "journey.exit_chaos": _journey_exit_chaos,
}


def gen_journey(name):
    return [{"action": a, "params": {}} for a in JOURNEYS[name]()]


def gen_replay(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------
PROFILES = {
    "smoke": {
        "kinds": [("journey", "journey.artist", 1),
                  ("journey", "journey.exit_chaos", 1),
                  ("monkey", None, 2, 25)],
        "policies": ["accept", "reject"],
        "timeout": 90,
    },
    "quick": {
        "kinds": [("journey", None, None, None)] * 1,
        "policies": ["accept", "reject", "random"],
        "timeout": 120,
    },
    "full": {
        "kinds": [("journey", None, None, None)] * 1,
        "policies": ["accept", "reject", "random"],
        "timeout": 180,
    },
}


def build_matrix(profile="quick"):
    """Return list of scenario specs: dicts for qa.runner.run_scenario."""
    import zlib
    rng = random.Random(zlib.crc32(profile.encode()) & 0xFFFF)
    specs = []

    def add(kind, name, seed, policy, steps_spec):
        specs.append({"id": "%s_%s_%s_%s" % (kind, name, policy, seed),
                      "kind": kind, "name": name, "seed": seed,
                      "policy": policy, "steps_spec": steps_spec})

    if profile == "smoke":
        for jname in ("journey.artist", "journey.exit_chaos"):
            for policy in ("accept", "reject"):
                add("journey", jname, 1, policy,
                    {"generator": "journey", "name": jname})
        for seed in range(2):
            for policy in ("accept", "random"):
                add("monkey", "m25", seed, policy,
                    {"generator": "monkey", "steps": 25})
        for policy in ("accept",):
            add("tree", "t2x2", 7, policy,
                {"generator": "tree", "fanout": 2, "depth": 2})
        add("pairwise", "pw", 1, "accept", {"generator": "pairwise"})
    elif profile == "quick":
        for jname in JOURNEYS:
            for policy in ("accept", "reject", "random"):
                add("journey", jname, rng.randint(1, 10**6), policy,
                    {"generator": "journey", "name": jname})
        for seed in range(8):
            for policy in ("accept", "reject", "random"):
                add("monkey", "m80", seed, policy,
                    {"generator": "monkey", "steps": 80})
        for seed in (3, 11, 42):
            for policy in ("accept", "reject"):
                add("tree", "t3x3", seed, policy,
                    {"generator": "tree", "fanout": 3, "depth": 3})
        for policy in ("accept", "reject"):
            add("pairwise", "pw", 5, policy, {"generator": "pairwise"})
    else:  # full
        specs.extend(build_matrix("quick"))
        for seed in range(8, 24):
            for policy in ("accept", "reject", "random"):
                add("monkey", "m150", seed, policy,
                    {"generator": "monkey", "steps": 150})
        for seed in range(12):
            for policy in ("accept", "reject", "random"):
                add("tree", "t4x3", seed, policy,
                    {"generator": "tree", "fanout": 4, "depth": 3})
    return specs
