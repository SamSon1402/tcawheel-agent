"""Drift detector should flag a genuine adverse shift and ignore noise."""
from tcawheel.analytics.slippage import detect_drift, ewma_baseline


def test_ewma_baseline_weights_recent_more():
    rising = [1.0, 1.0, 1.0, 5.0]
    flat = [1.0, 1.0, 1.0, 1.0]
    assert ewma_baseline(rising)[0] > ewma_baseline(flat)[0]


def test_flags_adverse_shift():
    # Stable ~2.2 bps then a jump to 3.9 — the TRQX pattern.
    series = [2.1, 2.2, 2.0, 2.3, 2.2, 2.4, 2.3, 2.6, 3.1, 3.9]
    drift = detect_drift("TRQX", series)
    assert drift.delta_bps > 0
    assert drift.is_adverse


def test_ignores_flat_venue():
    series = [1.8, 1.7, 1.9, 1.8, 1.8, 1.9, 1.7, 1.8, 1.8, 1.8]
    drift = detect_drift("XLON", series)
    assert not drift.is_adverse


def test_improving_venue_not_flagged():
    # Slippage falling is good — never adverse.
    series = [3.0, 2.8, 2.6, 2.4, 2.2, 2.0, 1.8, 1.6, 1.4, 1.2]
    drift = detect_drift("SGMX", series)
    assert drift.delta_bps < 0
    assert not drift.is_adverse
