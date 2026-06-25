"""Week-over-week slippage drift detection.

A venue is flagged only when its realised slippage has moved *adversely* AND that
move is large relative to its own recent variability. We use an EWMA baseline so
the detector adapts to each venue's regime instead of a global threshold.
"""
from __future__ import annotations

import numpy as np

from tcawheel.models import SlippageDrift

# A z-score above this, in the adverse (higher-cost) direction, is a flag.
ADVERSE_Z = 2.0


def ewma_baseline(history_bps: list[float], halflife: int = 5) -> tuple[float, float]:
    """Return (EWMA mean, EWMA std) of a slippage history, newest value last.

    Halflife is in samples (trading days). Older observations decay smoothly so a
    structural shift surfaces quickly without over-reacting to a single print.
    """
    if len(history_bps) < 2:
        raise ValueError("need at least two observations to form a baseline")

    x = np.asarray(history_bps, dtype=float)
    alpha = 1.0 - np.exp(np.log(0.5) / halflife)
    weights = (1.0 - alpha) ** np.arange(len(x))[::-1]
    weights /= weights.sum()

    mean = float(np.dot(weights, x))
    var = float(np.dot(weights, (x - mean) ** 2))
    return mean, float(np.sqrt(var))


def detect_drift(venue: str, slippage_history_bps: list[float]) -> SlippageDrift:
    """Detect adverse WoW drift for a single venue.

    `slippage_history_bps` is the daily realised slippage series, oldest first,
    with the current day as the final element.
    """
    current = slippage_history_bps[-1]
    baseline_mean, baseline_std = ewma_baseline(slippage_history_bps[:-1])

    # Guard against a zero-variance baseline (perfectly flat venue).
    std = max(baseline_std, 0.1)
    z = (current - baseline_mean) / std
    delta = current - baseline_mean

    return SlippageDrift(
        venue=venue,
        slippage_now_bps=round(current, 2),
        slippage_baseline_bps=round(baseline_mean, 2),
        delta_bps=round(delta, 2),
        zscore=round(z, 2),
        is_adverse=(delta > 0 and z >= ADVERSE_Z),  # higher slippage = worse
    )
