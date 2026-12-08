"""Core scoring logic. Standard library only."""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional, Tuple

REQUIRED_COLUMNS = ("promiser", "promised_on", "due_date", "confidence", "delivered_on")


@dataclass(frozen=True)
class Commitment:
    promiser: str
    promised_on: date
    due: date
    confidence: float          # stated probability of delivering by `due`, in (0, 1]
    delivered_on: Optional[date]


@dataclass(frozen=True)
class Reliability:
    promiser: str
    n: int                     # resolved commitments (hit or miss)
    mean_stated: float
    hit_rate: float
    brier: float
    ratio: float               # hit_rate / mean_stated  (<1 = overconfident)
    p80_slip_days: int         # 80th percentile of days late (hits count as 0)
    status: str                # "ok" or "insufficient data"


def parse_confidence(raw: str, row: int = 0) -> float:
    s = str(raw).strip().rstrip("%")
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f"row {row}: confidence {raw!r} is not a number")
    if v > 1:
        v /= 100.0
    if not (0 < v <= 1):
        raise ValueError(f"row {row}: confidence {raw!r} must be in (0, 1] or (0, 100]")
    return v


def _d(raw: str) -> Optional[date]:
    raw = (raw or "").strip()
    return date.fromisoformat(raw) if raw else None


def load_commitments(path: str) -> List[Commitment]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        out = []
        for i, r in enumerate(reader, start=2):
            out.append(Commitment(
                promiser=r["promiser"].strip(),
                promised_on=date.fromisoformat(r["promised_on"].strip()),
                due=date.fromisoformat(r["due_date"].strip()),
                confidence=parse_confidence(r["confidence"], i),
                delivered_on=_d(r["delivered_on"]),
            ))
        return out


def _delivered(c: Commitment, as_of: date) -> Optional[date]:
    return c.delivered_on if c.delivered_on and c.delivered_on <= as_of else None


def outcome(c: Commitment, as_of: date) -> Optional[int]:
    """1 = delivered on/before due, 0 = missed, None = still pending."""
    d = _delivered(c, as_of)
    if d is not None:
        return 1 if d <= c.due else 0
    return 0 if as_of > c.due else None


def brier(pairs: Iterable[Tuple[float, int]]) -> float:
    """Mean squared error between stated probability and outcome. 0 is perfect; 0.25 = always saying 50%."""
    pairs = list(pairs)
    if not pairs:
        raise ValueError("no resolved commitments")
    return sum((p - o) ** 2 for p, o in pairs) / len(pairs)


def _percentile(values: List[int], q: float) -> int:
    """Nearest-rank percentile."""
    if not values:
        return 0
    v = sorted(values)
    k = max(0, math.ceil(q * len(v)) - 1)
    return v[k]


def _resolved(cs: Iterable[Commitment], as_of: date):
    for c in cs:
        o = outcome(c, as_of)
        if o is not None:
            yield c, o


def _reliability(name: str, cs: List[Commitment], as_of: date, min_n: int) -> Reliability:
    res = list(_resolved(cs, as_of))
    n = len(res)
    if n == 0:
        return Reliability(name, 0, 0.0, 0.0, 0.0, 0.0, 0, "insufficient data")
    pairs = [(c.confidence, o) for c, o in res]
    mean_stated = sum(p for p, _ in pairs) / n
    hit_rate = sum(o for _, o in pairs) / n
    slips = []
    for c, o in res:
        d = _delivered(c, as_of)
        if d is not None:
            slips.append(max(0, (d - c.due).days))
    return Reliability(
        promiser=name, n=n, mean_stated=mean_stated, hit_rate=hit_rate,
        brier=brier(pairs), ratio=hit_rate / mean_stated,
        p80_slip_days=_percentile(slips, 0.8),
        status="ok" if n >= min_n else "insufficient data",
    )


def score(commitments: List[Commitment], as_of: date, min_n: int = 20) -> Dict[str, Reliability]:
    groups: Dict[str, List[Commitment]] = defaultdict(list)
    for c in commitments:
        groups[c.promiser].append(c)
    return {name: _reliability(name, cs, as_of, min_n) for name, cs in sorted(groups.items())}


def calibration_table(commitments: List[Commitment], as_of: date,
                      promiser: Optional[str] = None) -> List[Tuple[float, int, float]]:
    """(stated level, n, actual hit rate) grouped by the exact stated confidence."""
    buckets: Dict[float, List[int]] = defaultdict(list)
    for c, o in _resolved((x for x in commitments if promiser in (None, x.promiser)), as_of):
        buckets[round(c.confidence, 2)].append(o)
    return [(lvl, len(v), sum(v) / len(v)) for lvl, v in sorted(buckets.items())]


def calibrated_confidence(stated: float, ratio: float) -> float:
    """Scale a newly stated confidence by the promiser's historical hit/stated ratio."""
    return max(0.0, min(1.0, stated * ratio))


def calibrated_date(due: date, p80_slip_days: int) -> date:
    """A date this promiser has historically met ~80% of the time, given they slip past `due`."""
    return due + timedelta(days=p80_slip_days)


def render_markdown(results: Dict[str, Reliability], as_of: date, min_n: int) -> str:
    ok = sorted((r for r in results.values() if r.status == "ok"), key=lambda r: r.ratio)
    thin = [r for r in results.values() if r.status != "ok"]
    lines = [
        f"# Promise reliability report (as of {as_of.isoformat()})", "",
        "Ratio = actual hit rate / mean stated confidence. Below 1.00 means overconfident.",
        f"Promisers with fewer than {min_n} resolved commitments are suppressed.", "",
        "| Promiser | n | Stated | Actual | Ratio | Brier | P80 slip (days) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in ok:
        lines.append(f"| {r.promiser} | {r.n} | {r.mean_stated:.0%} | {r.hit_rate:.0%} | "
                     f"{r.ratio:.2f} | {r.brier:.3f} | {r.p80_slip_days} |")
    if thin:
        lines += ["", "**Insufficient data (not scored):** " +
                  ", ".join(f"{r.promiser} (n={r.n})" for r in thin)]
    lines += ["", "Brier reference: 0.000 = perfect, 0.250 = always stating 50%."]
    return "\n".join(lines) + "\n"

# Created by Avash Mohanty, 2026
