# -*- coding: utf-8 -*-
"""CLI: run the scenario matrix and produce a markdown report.

  python -m qa.run_matrix --profile smoke|quick|full
"""
import argparse
import sys

from .analyze import analyze
from .runner import run_matrix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="smoke",
                    choices=["smoke", "quick", "full"])
    ap.add_argument("--logs", default=None)
    ap.add_argument("--no-shrink", action="store_true")
    args = ap.parse_args()
    results = run_matrix(args.profile, logs_dir=args.logs,
                         shrink_crashes=not args.no_shrink)
    report = analyze(args.logs or "qa/logs")
    crashed = sum(1 for r in results if r["crashed"])
    print("\n===== REPORT =====\n")
    print(report)
    print("Report saved to %s" % (args.logs or "qa/logs") + "/report.md")
    return 1 if crashed else 0


if __name__ == "__main__":
    sys.exit(main())
