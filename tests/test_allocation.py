"""Allocation solver should respect the wheel constraints and reduce cost."""
from tcawheel.analytics.allocation import (
    DEFAULT_CAP,
    MIN_VENUE_FLOOR,
    current_allocation,
    solve_allocation,
)
from tcawheel.data.tca_store import SyntheticTCAStore


def _venues():
    return SyntheticTCAStore().venue_stats()


def test_weights_sum_to_100():
    alloc = solve_allocation(_venues())
    assert abs(sum(alloc.weights.values()) - 100.0) < 0.5


def test_respects_venue_cap():
    alloc = solve_allocation(_venues())
    assert max(alloc.weights.values()) <= DEFAULT_CAP * 100 + 0.5


def test_keeps_minimum_venues_live():
    alloc = solve_allocation(_venues())
    live = [w for w in alloc.weights.values() if w > MIN_VENUE_FLOOR * 100]
    assert len(live) >= 4


def test_proposal_not_worse_than_current():
    venues = _venues()
    cur = current_allocation(venues)
    proposed = solve_allocation(venues)
    assert proposed.expected_shortfall_bps <= cur.expected_shortfall_bps + 1e-6
