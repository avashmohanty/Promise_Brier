# promise-brier

Score how reliable each person's, team's or vendor's date promises actually are, then plan with calibrated dates instead of hopeful ones.

![Calibration chart comparing stated confidence to actual hit rate for three sources: one sits well below the perfect-calibration diagonal, one tracks it, one sits above it.](assets/sample_output.png)

![Social card for promise-brier: calibration chart with the measured result that a stated 80% average delivered 56% for the overconfident source.](assets/linkedin_card.png)

## Problem
- A date promise ("we'll deliver by the 15th, 90% sure") is recorded once and never checked against what happened.
- Trust in a vendor or team is gut feel. There is no number to put in a steering deck, and no way to tell an overconfident source from a sandbagger.

## Approach
- Log every commitment with a **stated confidence**, the due date and the actual delivery date (one CSV row each).
- Per promiser, compute:
  - **Brier score** $BS = \frac{1}{N}\sum (p_i - o_i)^2$ (0 = perfect, 0.25 = always saying 50%)
  - **Ratio** = actual hit rate / mean stated confidence (below 1.00 = overconfident)
  - **P80 slip**: the 80th percentile of days late, which gives a date this source has historically met about 80% of the time
- Sources with fewer than 20 resolved commitments are suppressed, not scored.
- Standard library only. matplotlib is optional (chart).

## Measured result (synthetic benchmark)
Run on `data/sample_commitments.csv`: 228 **synthetic** commitments with planted hit rates (seed 42, no real people or vendors).

| Promiser | n | Stated | Actual | Ratio | Brier | P80 slip |
|---|---:|---:|---:|---:|---:|---:|
| Vendor A (planted overconfident) | 80 | 80% | 56% | 0.70 | 0.305 | 11 days |
| Team B (planted calibrated) | 80 | 80% | 79% | 0.98 | 0.150 | 1 day |
| Stakeholder C (planted sandbagger) | 60 | 60% | 85% | 1.42 | 0.210 | 0 days |
| Vendor D | 8 | | | suppressed | | |

- Vendor A's Brier score (0.305) is worse than a coin-flip forecaster (0.250).
- `--calibrate "Vendor A:0.9:2026-07-15"` turns a stated 90% into **63%** and moves the planning date to **2026-07-26**.
- Caveat: this proves the tool recovers planted gaps. It does not show real-world vendors behave this way. Run it on your own log before quoting any number.

## Quick start
```bash
pip install -r requirements.txt
python -m promise_brier data/sample_commitments.csv --as-of 2026-06-30 --out out
python -m promise_brier data/sample_commitments.csv --as-of 2026-06-30 --calibrate "Vendor A:0.9:2026-07-15"
python -m pytest -q
```
Input columns: `promiser, promised_on, due_date, confidence, delivered_on` (confidence as `0.9`, `90` or `90%`; leave `delivered_on` empty if undelivered).

## Limits
- You must capture confidence at the moment of commitment. Asking later gives hindsight-biased numbers.
- Small samples are noisy: treat scores as a prior, not a verdict.
- Once people know they are scored they may sandbag. Score the process, not the person.
- Renegotiated dates need a rule you apply consistently (this tool counts the original due date).

## License
MIT. All sample data is synthetic.

Created by Avash Mohanty, 2026
