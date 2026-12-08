"""Regenerate assets/sample_output.png and assets/linkedin_card.png from the synthetic sample data."""
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from card import make_card  # noqa: E402
from promise_brier import load_commitments  # noqa: E402
from promise_brier.plot import plot_calibration  # noqa: E402

AS_OF = date(2026, 6, 30)
cs = load_commitments(os.path.join(ROOT, "data/sample_commitments.csv"))
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
plot_calibration(cs, AS_OF, path=os.path.join(ROOT, "assets/sample_output.png"))
make_card(
    os.path.join(ROOT, "assets/linkedin_card.png"), "promise-brier",
    "Score how reliable each team's and vendor's date promises actually are.",
    ["Brier score and calibration curve per promiser",
     "Discount factor to apply to new promises",
     "P80 slip days: a date you can actually plan on"],
    "Stated 80% on average, delivered 56% (ratio 0.70) for the overconfident source; calibrated source: ratio 0.98.",
    lambda ax: plot_calibration(cs, AS_OF, ax=ax),
)
print("assets written")

# Created by Avash Mohanty, 2026
