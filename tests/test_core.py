from datetime import date

import pytest

from promise_brier import (Commitment, brier, calibrated_confidence, calibrated_date,
                           load_commitments, outcome, score)
from promise_brier.core import _percentile, parse_confidence

AS_OF = date(2026, 6, 30)


def c(conf, due, delivered, name="X"):
    return Commitment(name, date(2026, 1, 1), due, conf,
                      date.fromisoformat(delivered) if delivered else None)


def test_brier_known_values():
    assert brier([(1.0, 1), (0.0, 0)]) == 0.0
    assert brier([(0.5, 1), (0.5, 0)]) == pytest.approx(0.25)
    assert brier([(0.9, 0)]) == pytest.approx(0.81)


def test_brier_empty_raises():
    with pytest.raises(ValueError):
        brier([])


def test_outcome_hit_miss_pending():
    assert outcome(c(0.9, date(2026, 3, 1), "2026-03-01"), AS_OF) == 1
    assert outcome(c(0.9, date(2026, 3, 1), "2026-03-02"), AS_OF) == 0
    assert outcome(c(0.9, date(2026, 3, 1), None), AS_OF) == 0        # overdue, undelivered
    assert outcome(c(0.9, date(2026, 12, 1), None), AS_OF) is None    # not yet due
    assert outcome(c(0.9, date(2026, 12, 1), "2026-07-15"), AS_OF) is None  # delivery after as_of


@pytest.mark.parametrize("raw,exp", [("90", 0.9), ("90%", 0.9), ("0.9", 0.9), ("1", 1.0)])
def test_parse_confidence(raw, exp):
    assert parse_confidence(raw) == pytest.approx(exp)


@pytest.mark.parametrize("raw", ["0", "-5", "abc", "150"])
def test_parse_confidence_rejects(raw):
    with pytest.raises(ValueError):
        parse_confidence(raw)


def test_percentile_nearest_rank():
    assert _percentile([0, 0, 0, 0, 10], 0.8) == 0
    assert _percentile([1, 2, 3, 4, 5], 0.8) == 4
    assert _percentile([], 0.8) == 0


def test_min_n_suppresses():
    cs = [c(0.9, date(2026, 3, 1), "2026-03-01") for _ in range(5)]
    r = score(cs, AS_OF, min_n=20)["X"]
    assert r.status == "insufficient data" and r.n == 5


def test_calibration_helpers():
    assert calibrated_confidence(0.9, 0.65) == pytest.approx(0.585)
    assert calibrated_confidence(0.9, 2.0) == 1.0
    assert calibrated_date(date(2026, 7, 15), 9) == date(2026, 7, 24)


def test_missing_column_error(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("promiser,due_date\nA,2026-01-01\n")
    with pytest.raises(ValueError, match="missing columns"):
        load_commitments(str(p))


def test_sample_data_recovers_planted_calibration():
    res = score(load_commitments("data/sample_commitments.csv"), AS_OF, min_n=20)
    a, b, s, d = res["Vendor A"], res["Team B"], res["Stakeholder C"], res["Vendor D"]
    assert a.ratio < 0.8            # planted ~0.57/0.80 overconfident
    assert 0.9 < b.ratio < 1.1      # planted ~calibrated
    assert s.ratio > 1.2            # planted sandbagger
    assert d.status == "insufficient data"
    assert a.brier > b.brier
