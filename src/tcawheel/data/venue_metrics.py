"""Helpers for turning raw venue stats into review-ready deltas."""
from __future__ import annotations

from tcawheel.analytics.slippage import detect_drift
from tcawheel.data.tca_store import TCAStore
from tcawheel.models import SlippageDrift


def all_drifts(store: TCAStore) -> list[SlippageDrift]:
    """Run drift detection for every venue currently receiving flow."""
    drifts: list[SlippageDrift] = []
    for v in store.venue_stats():
        history = store.slippage_history(v.code)
        if len(history) >= 3:
            drifts.append(detect_drift(v.code, history))
    return drifts
