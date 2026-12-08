from __future__ import annotations

import argparse
import csv
import os
from datetime import date

from .core import (calibrated_confidence, calibrated_date, load_commitments, render_markdown,
                   score)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="promise-brier", description=__doc__)
    p.add_argument("input", help="commitments CSV")
    p.add_argument("--as-of", required=True, help="evaluation date, YYYY-MM-DD")
    p.add_argument("--min-n", type=int, default=20, help="min resolved commitments to score a promiser")
    p.add_argument("--out", default="out", help="output directory")
    p.add_argument("--calibrate", metavar="PROMISER:STATED:DUE",
                   help='e.g. "Vendor A:0.9:2026-07-15" prints calibrated confidence and P80 date')
    a = p.parse_args(argv)

    as_of = date.fromisoformat(a.as_of)
    commitments = load_commitments(a.input)
    results = score(commitments, as_of, a.min_n)
    os.makedirs(a.out, exist_ok=True)

    with open(os.path.join(a.out, "reliability.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["promiser", "n", "mean_stated", "hit_rate", "ratio", "brier", "p80_slip_days", "status"])
        for r in results.values():
            w.writerow([r.promiser, r.n, f"{r.mean_stated:.4f}", f"{r.hit_rate:.4f}",
                        f"{r.ratio:.4f}", f"{r.brier:.4f}", r.p80_slip_days, r.status])
    md = render_markdown(results, as_of, a.min_n)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)

    try:
        from .plot import plot_calibration
        plot_calibration(commitments, as_of, a.min_n, path=os.path.join(a.out, "calibration.png"))
    except ImportError:
        print("matplotlib not installed: skipped calibration.png")

    if a.calibrate:
        name, stated, due = a.calibrate.split(":", 2)
        r = results.get(name)
        if r is None or r.status != "ok":
            print(f"{name}: insufficient data, no calibration applied")
        else:
            cc = calibrated_confidence(float(stated), r.ratio)
            cd = calibrated_date(date.fromisoformat(due), r.p80_slip_days)
            print(f"{name}: stated {float(stated):.0%} -> calibrated {cc:.0%}; "
                  f"P80 date {cd.isoformat()} (due {due})")
    return 0

# Created by Avash Mohanty, 2026
