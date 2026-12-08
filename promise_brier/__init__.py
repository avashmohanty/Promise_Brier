"""promise-brier: score the reliability of date commitments."""
from .core import (  # noqa: F401
    Commitment, Reliability, load_commitments, outcome, brier, score,
    calibration_table, calibrated_confidence, calibrated_date, render_markdown,
)

__version__ = "0.1.0"

# Created by Avash Mohanty, 2026
