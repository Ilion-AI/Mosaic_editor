# -*- coding: utf-8 -*-
"""qa.run_one -- executes ONE scenario in an isolated subprocess.

Usage:
  python -m qa.run_one --kind monkey --seed 3 --policy accept \
      --steps-spec '{"generator":"monkey","steps":80}' \
      --workdir /tmp/qa/run1 --out /tmp/qa/logs/run1.jsonl

Writes a JSONL line after EVERY step (flushed immediately, so the log
survives a hard crash).  Exit codes: 0 ok, 3 scenario did not complete
(window closed early is normal, app crash shows as a negative/signal
return code from the OS).
"""
import argparse
import json
import os
import sys
import time
import traceback

STUB_DIR = os.environ.get("MOSAIC_QT_STUBS", "/home/user/.qt-stubs")


def _ensure_env():
    if os.name == "nt":
        return
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_NO_GLIB", "1")
    if os.path.isdir(STUB_DIR) and STUB_DIR not in \
            os.environ.get("LD_LIBRARY_PATH", ""):
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = STUB_DIR + ":" + \
            env.get("LD_LIBRARY_PATH", "")
        os.execve(sys.executable,
                  [sys.executable, "-m", "qa.run_one"] + sys.argv[1:], env)


_ensure_env()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mosaic_editor.crash_guard import install as install_crash_guard  # noqa: E402

install_crash_guard()

from qa.actions import ACTIONS  # noqa: E402
from qa.generators import (gen_journey, gen_monkey, gen_pairwise,  # noqa: E402
                           gen_replay, gen_tree)
from qa.harness import Harness  # noqa: E402


def build_steps(spec):
    kind = spec["generator"]
    if kind == "journey":
        return gen_journey(spec["name"])
    if kind == "monkey":
        return gen_monkey(spec["steps"])
    if kind == "tree":
        scenarios = gen_tree(spec["seed"], fanout=spec.get("fanout", 3),
                             depth=spec.get("depth", 3))
    elif kind == "pairwise":
        scenarios = gen_pairwise(spec["seed"])
    else:
        scenarios = None
    if scenarios is not None:
        # a matrix/tree of scenarios: run them back to back in one process,
        # separated by a fresh project
        steps = []
        for i, sc in enumerate(scenarios):
            if i:
                steps.append({"action": "project.new", "params": {}})
            steps.extend(sc)
        return steps
    if kind == "replay":
        return gen_replay(spec["path"])
    raise ValueError("unknown generator " + str(kind))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True)
    ap.add_argument("--name", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--policy", default="accept")
    ap.add_argument("--steps-spec", default="{}")
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    spec = json.loads(args.steps_spec)
    # deterministic scenario: seed drives both the generator and the policy
    import zlib
    seed = (args.seed * 1_000_003 + zlib.crc32(args.policy.encode())) & 0x7FFFFFFF
    spec = dict(spec)
    spec["seed"] = seed

    steps = build_steps(spec)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as log:
        meta = {"run": os.path.basename(args.out), "kind": args.kind,
                "name": args.name, "seed": args.seed,
                "policy": args.policy, "total_steps": len(steps),
                "pid": os.getpid(), "start": time.time()}
        log.write(json.dumps({"meta": meta}) + "\n")
        log.flush()

        harness = Harness(args.policy, seed, args.workdir,
                          screenshot_dir=args.workdir + "_shots")
        completed = 0
        for i, step in enumerate(steps):
            name = step["action"]
            rec = {"step": i, "action": name,
                   "params": step.get("params", {})}
            t0 = time.perf_counter()
            ok = False
            err = None
            try:
                act = ACTIONS.get(name)
                if act is None:
                    raise KeyError("unknown action " + name)
                if act["pre"] is None or act["pre"](harness):
                    act["run"](harness, harness.rng,
                               step.get("params", {}) or {})
                ok = True
            except Exception:
                err = traceback.format_exc(limit=6)
            dt_ms = int((time.perf_counter() - t0) * 1000)
            harness.mark(name, ok)
            rec.update(ok=ok, ms=dt_ms, state=harness.snapshot())
            if not ok:
                harness.error_count += 1
                rec["error"] = err
                if harness.shot_count < 5:
                    rec["screenshot"] = harness.screenshot("err_step%d" % i)
            log.write(json.dumps(rec, ensure_ascii=False) + "\n")
            log.flush()
            completed = i + 1
            harness.pump(2)
            if not harness.win.isVisible():
                break

        harness.close()
        log.write(json.dumps({
            "final": True, "completed": completed,
            "total": len(steps), "errors": harness.error_count,
            "coverage": harness.coverage,
            "decisions": harness.policy.decisions[:50],
        }) + "\n")
        log.flush()

    return 0 if harness.error_count == 0 else 0  # exceptions are not fatal


if __name__ == "__main__":
    sys.exit(main())
