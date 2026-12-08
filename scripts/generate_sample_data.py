"""Generate the SYNTHETIC sample dataset (no real people, vendors, or projects).

Each promiser has a planted true hit rate per stated confidence level, so the tool's
output can be checked against known ground truth.
"""
import csv
import random
from datetime import date, timedelta

SEED = 42
rng = random.Random(SEED)

# promiser -> (n commitments, {stated confidence: true hit probability})
PROFILES = {
    "Vendor A":      (80, {0.7: 0.55, 0.9: 0.58}),   # overconfident
    "Team B":        (80, {0.7: 0.70, 0.9: 0.88}),   # well calibrated
    "Stakeholder C": (60, {0.5: 0.78, 0.7: 0.85}),   # sandbagger (underconfident)
    "Vendor D":      (8,  {0.9: 0.50}),              # too few to score
}
START = date(2025, 1, 6)


def main(path="data/sample_commitments.csv"):
    rows = []
    for name, (n, table) in PROFILES.items():
        levels = sorted(table)
        for i in range(n):
            promised = START + timedelta(days=rng.randint(0, 400))
            due = promised + timedelta(days=rng.randint(10, 45))
            conf = levels[i % len(levels)]
            hit = rng.random() < table[conf]
            delivered = due - timedelta(days=rng.randint(0, 3)) if hit else due + timedelta(days=rng.randint(1, 21))
            rows.append((name, promised.isoformat(), due.isoformat(), conf, delivered.isoformat()))
    rows.sort(key=lambda r: (r[1], r[0]))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["promiser", "promised_on", "due_date", "confidence", "delivered_on"])
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    main()

# Created by Avash Mohanty, 2026
