"""Calibration chart (matplotlib optional)."""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from .core import Commitment, calibration_table, score

PALETTE = ["#1f3a5f", "#e07b00", "#2a9d8f", "#8d5a97", "#6c757d"]


def plot_calibration(commitments: List[Commitment], as_of: date, min_n: int = 20,
                     ax=None, path: Optional[str] = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    ax.plot([0.4, 1], [0.4, 1], "--", color="#999999", lw=1, label="Perfect calibration")
    res = score(commitments, as_of, min_n)
    i = 0
    for name, r in res.items():
        if r.status != "ok":
            continue
        tbl = [(lvl, hit) for lvl, n, hit in calibration_table(commitments, as_of, name) if n >= 5]
        if len(tbl) < 2:
            continue
        ax.plot([t[0] for t in tbl], [t[1] for t in tbl], "o-", color=PALETTE[i % len(PALETTE)],
                lw=2, label=f"{name} (ratio {r.ratio:.2f})")
        i += 1
    ax.set_xlabel("Stated confidence")
    ax.set_ylabel("Actual hit rate")
    ax.set_xlim(0.4, 1.0)
    ax.set_ylim(0.3, 1.02)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.set_title("Stated confidence vs. what actually happened", fontsize=10)
    if own:
        fig.tight_layout()
        if path:
            fig.savefig(path)
        plt.close(fig)
    return ax

# Created by Avash Mohanty, 2026
