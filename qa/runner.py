# -*- coding: utf-8 -*-
"""qa.runner -- runs the scenario matrix in isolated subprocesses,
detects hard crashes and shrinks failing sequences (delta debugging).
"""
import json
import os
import subprocess
import sys

from .generators import build_matrix

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB_DIR = os.environ.get("MOSAIC_QT_STUBS", "/home/user/.qt-stubs")


def child_env():
    env = dict(os.environ)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    env.setdefault("QT_NO_GLIB", "1")
    env["PYTHONPATH"] = REPO + os.pathsep + env.get("PYTHONPATH", "")
    if os.name != "nt" and os.path.isdir(STUB_DIR):
        env["LD_LIBRARY_PATH"] = STUB_DIR + ":" + \
            env.get("LD_LIBRARY_PATH", "")
    return env


def _read_log(path):
    meta, records, final = None, [], None
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if "meta" in obj:
                    meta = obj["meta"]
                elif "final" in obj:
                    final = obj
                else:
                    records.append(obj)
    except OSError:
        pass
    return meta, records, final


def run_scenario(spec, logs_dir, timeout=120):
    os.makedirs(logs_dir, exist_ok=True)
    out = os.path.join(logs_dir, spec["id"] + ".jsonl")
    workdir = os.path.join(logs_dir, "_wd_" + spec["id"])
    cmd = [sys.executable, "-m", "qa.run_one",
           "--kind", spec["kind"], "--name", str(spec.get("name", "")),
           "--seed", str(spec["seed"]), "--policy", spec["policy"],
           "--steps-spec", json.dumps(spec["steps_spec"]),
           "--workdir", workdir, "--out", out]
    try:
        proc = subprocess.run(cmd, env=child_env(), cwd=REPO,
                              capture_output=True, text=True,
                              timeout=timeout)
        returncode = proc.returncode
        stderr_tail = (proc.stderr or "")[-2000:]
    except subprocess.TimeoutExpired as exc:
        returncode, stderr_tail = -999, "TIMEOUT after %ss" % timeout

    meta, records, final = _read_log(out)
    crashed = returncode not in (0,)
    result = {
        "id": spec["id"], "kind": spec["kind"], "name": spec.get("name"),
        "seed": spec["seed"], "policy": spec["policy"],
        "returncode": returncode, "crashed": crashed,
        "steps_total": (meta or {}).get("total_steps", 0),
        "steps_done": (final or {}).get("completed", len(records)),
        "soft_errors": (final or {}).get("errors",
                                         sum(1 for r in records
                                             if not r.get("ok"))),
        "coverage": (final or {}).get("coverage", {}),
        "log": out, "stderr_tail": stderr_tail,
        "last_actions": [r["action"] for r in records[-5:]],
        "records": records,
    }
    return result


def save_replay(spec, records, n, path):
    """Persist the first *n* records as a deterministic replay file."""
    steps = [{"action": r["action"], "params": r.get("params", {})}
             for r in records[:n]]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(steps, f)
    return {"id": spec["id"] + "_shrink", "kind": "replay",
            "name": spec.get("name"), "seed": spec["seed"],
            "policy": spec["policy"],
            "steps_spec": {"generator": "replay", "path": path}}


def shrink(spec, logs_dir, timeout=120, max_rounds=6):
    """Bisect a crashing scenario down to a minimal crashing prefix."""
    spec = dict(spec)
    spec["id"] = spec["id"] + "_orig"
    base = run_scenario(spec, logs_dir, timeout)
    if not base["crashed"] or not base["records"]:
        return None
    records = base["records"]
    path = os.path.join(logs_dir, spec["id"] + "_replay.json")
    lo, hi = 1, len(records)
    best = base
    for _ in range(max_rounds):
        if lo >= hi:
            break
        mid = (lo + hi) // 2
        probe_spec = save_replay(spec, records, mid, path)
        res = run_scenario(probe_spec, logs_dir, timeout)
        if res["crashed"]:
            hi = mid
            best = res
        else:
            lo = mid + 1
    best["minimal_steps"] = hi
    best["orig_steps"] = len(records)
    return best


def run_matrix(profile="quick", logs_dir=None, shrink_crashes=True):
    logs_dir = logs_dir or os.path.join(REPO, "qa", "logs")
    os.makedirs(logs_dir, exist_ok=True)
    specs = build_matrix(profile)
    results = []
    for i, spec in enumerate(specs):
        res = run_scenario(spec, logs_dir)
        results.append(res)
        status = "CRASH" if res["crashed"] else (
            "errs" if res["soft_errors"] else "ok")
        print("[%3d/%3d] %-40s %-8s steps %4d/%4d soft_errors %3d %s"
              % (i + 1, len(specs), res["id"], status,
                 res["steps_done"], res["steps_total"],
                 res["soft_errors"],
                 res["stderr_tail"][-120:] if res["crashed"] else ""),
              flush=True)
        if res["crashed"] and shrink_crashes:
            s = shrink(spec, logs_dir, timeout=60)
            if s:
                res["shrink"] = {"minimal_steps": s.get("minimal_steps"),
                                 "orig_steps": s.get("orig_steps"),
                                 "last_actions": s.get("last_actions")}
                print("        shrink: crash reproduces on first %s/%s "
                      "steps, last: %s"
                      % (s.get("minimal_steps"), s.get("orig_steps"),
                         s.get("last_actions", [])[-3:]), flush=True)
    with open(os.path.join(logs_dir, "summary.json"), "w",
              encoding="utf-8") as f:
        slim = [{k: v for k, v in r.items() if k != "records"}
                for r in results]
        json.dump(slim, f, ensure_ascii=False, indent=1)
    return results
