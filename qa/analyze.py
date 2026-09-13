# -*- coding: utf-8 -*-
"""qa.analyze -- aggregates JSONL logs into a markdown report for
(further) agent analysis: crash clusters, error stats, coverage."""
import json
import os
from collections import Counter, defaultdict

from .generators import ACTIONS

REPORT_GROUPS = 12


def _err_type(rec):
    err = rec.get("error") or ""
    for line in err.splitlines()[::-1]:
        line = line.strip()
        if line and not line.startswith(" ") and ":" in line:
            return line.split(":")[0].strip()
        if line:
            return line[:60]
    return "Unknown"


def analyze(logs_dir, out_path=None):
    rows = []
    for fn in sorted(os.listdir(logs_dir)):
        if not fn.endswith(".jsonl"):
            continue
        meta, records, final = None, [], None
        with open(os.path.join(logs_dir, fn), encoding="utf-8") as f:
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
        rows.append((fn, meta, records, final))

    total_runs = len(rows)
    total_steps = sum(len(r) for _f, _m, r, _fi in rows)
    err_recs = [r for _f, _m, recs, _fi in rows for r in recs
                if not r.get("ok")]
    err_by_type = Counter(_err_type(r) for r in err_recs)
    err_by_action = Counter(r["action"] for r in err_recs)
    slowest = sorted(err_recs, key=lambda r: -r.get("ms", 0))[:5]

    # summary.json carries crash info (subprocess return codes)
    summary = []
    sfile = os.path.join(logs_dir, "summary.json")
    if os.path.exists(sfile):
        with open(sfile, encoding="utf-8") as f:
            summary = json.load(f)
    crashes = [s for s in summary if s.get("crashed")]
    shrinked = [s for s in summary if s.get("shrink")]

    # crash clusters: last 3 actions before the crash
    clusters = Counter()
    cluster_members = defaultdict(list)
    log_index = {fn: recs for fn, _m, recs, _fi in rows}
    for s in crashes:
        recs = log_index.get(os.path.basename(s["log"]), [])
        sig = tuple(r["action"] for r in recs[-3:]) or ("<empty>",)
        clusters[sig] += 1
        cluster_members[sig].append(s["id"])

    # coverage union
    cov = defaultdict(lambda: {"runs": 0, "errors": 0})
    for _f, _m, recs, final in rows:
        if final:
            for name, st in final.get("coverage", {}).items():
                cov[name]["runs"] += st.get("runs", 0)
                cov[name]["errors"] += st.get("errors", 0)

    lines = []
    lines.append("# QA matrix report\n")
    lines.append("Runs: **%d**, executed steps: **%d**, "
                 "soft errors: **%d**, hard crashes: **%d**\n"
                 % (total_runs, total_steps, len(err_recs), len(crashes)))
    if crashes:
        lines.append("\n## Hard crashes (process died)\n")
        lines.append("| run | policy | steps done/total | last actions | "
                     "shrink |")
        lines.append("|---|---|---|---|---|")
        for s in crashes:
            sh = s.get("shrink")
            lines.append("| `%s` | %s | %s/%s | %s | %s |" % (
                s["id"], s["policy"], s["steps_done"], s["steps_total"],
                " → ".join(s["last_actions"][-3:]),
                ("%s of %s steps" % (sh["minimal_steps"], sh["orig_steps"])
                 ) if sh else "-"))
    if clusters:
        lines.append("\n### Crash signatures (last 3 actions)\n")
        for sig, cnt in clusters.most_common(REPORT_GROUPS):
            lines.append("- `%s` — %d run(s), e.g. %s"
                         % (" → ".join(sig), cnt,
                           ", ".join(cluster_members[sig][:3])))
    if err_recs:
        lines.append("\n## Soft errors (caught, app survived)\n")
        lines.append("\nBy exception type:\n")
        for t, c in err_by_type.most_common(REPORT_GROUPS):
            lines.append("- `%s` — %d" % (t, c))
        lines.append("\nBy action:\n")
        for a, c in err_by_action.most_common(REPORT_GROUPS):
            lines.append("- `%s` — %d (coverage runs: %d)"
                         % (a, c, cov.get(a, {}).get("runs", 0)))
        if slowest:
            lines.append("\nSlowest failing steps:\n")
            for r in slowest:
                lines.append("- `%s` %s ms" % (r["action"],
                                               r.get("ms", 0)))
    lines.append("\n## Action coverage\n")
    lines.append("| action | runs | errors |")
    lines.append("|---|---|---|")
    for name in sorted(cov):
        lines.append("| `%s` | %d | %d |"
                     % (name, cov[name]["runs"], cov[name]["errors"]))
    known = set(ACTIONS)
    never = sorted(known - set(cov))
    if never:
        lines.append("\nNever executed: %s\n" % ", ".join("`%s`" % n
                                                          for n in never))

    report = "\n".join(lines) + "\n"
    out_path = out_path or os.path.join(logs_dir, "report.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    return report
