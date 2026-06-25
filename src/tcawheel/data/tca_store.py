"""Access to TCA + execution data.

In production this reads from Quod's Unity bus / TCA store. Here it ships with a
synthetic store so the agent and analytics run end-to-end offline. The interface
(`TCAStore`) is the seam: swap `SyntheticTCAStore` for a `UnityTCAStore` and
nothing upstream changes.
"""
from __future__ import annotations

from typing import Protocol

from tcawheel.models import VenueStats, VenueType


class TCAStore(Protocol):
    """Read interface every concrete store must satisfy."""

    def venue_stats(self, window_days: int = 5) -> list[VenueStats]: ...

    def slippage_history(self, venue: str, days: int = 10) -> list[float]: ...


class SyntheticTCAStore:
    """Deterministic synthetic store for demos and tests."""

    _SEED = {
        # code, name, type, alloc, fill, slippage, latency, reject, notional
        "XLON":     ("London Stock Exchange", VenueType.LIT,  26, 91.2, 1.8, 0.9, 0.4, 11.5e6),
        "CBOE-BXE": ("Cboe Europe BXE",       VenueType.LIT,  18, 88.4, 2.1, 1.1, 0.7, 7.9e6),
        "TRQX":     ("Turquoise",             VenueType.LIT,  18, 84.1, 3.9, 1.4, 1.6, 7.9e6),
        "CBOE-CXE": ("Cboe Europe CXE",       VenueType.LIT,  14, 89.0, 2.0, 1.0, 0.6, 6.1e6),
        "AQXE":     ("Aquis Exchange",        VenueType.LIT,   9, 86.7, 2.6, 1.2, 0.9, 3.9e6),
        "SGMX":     ("Sigma-X dark",          VenueType.DARK,  9, 79.3, 0.9, 1.8, 2.4, 3.9e6),
        "POSIT":    ("POSIT dark",            VenueType.DARK,  6, 81.0, 1.1, 1.9, 2.1, 2.6e6),
    }

    # 10-day slippage series ending today; TRQX shows a clear adverse shift.
    _SLIPPAGE_SERIES = {
        "TRQX": [2.1, 2.2, 2.0, 2.3, 2.2, 2.4, 2.3, 2.6, 3.1, 3.9],
        "XLON": [1.7, 1.8, 1.9, 1.7, 1.8, 1.8, 1.9, 1.8, 1.7, 1.8],
    }

    def venue_stats(self, window_days: int = 5) -> list[VenueStats]:
        out: list[VenueStats] = []
        for code, (name, vt, alloc, fill, slip, lat, rej, notional) in self._SEED.items():
            out.append(
                VenueStats(
                    code=code, name=name, venue_type=vt, allocation_pct=alloc,
                    fill_rate=fill, slippage_bps=slip, latency_ms=lat,
                    reject_rate=rej, notional_traded=notional,
                )
            )
        return out

    def slippage_history(self, venue: str, days: int = 10) -> list[float]:
        if venue in self._SLIPPAGE_SERIES:
            return self._SLIPPAGE_SERIES[venue][-days:]
        # Flat synthetic series around the venue's current level.
        base = next(s for c, (_, _, _, _, s, *_ ) in self._SEED.items() if c == venue)  # noqa
        return [base] * days


# INTEGRATION: replace with a store backed by the real feed, e.g.
#
# class UnityTCAStore:
#     def __init__(self, bus_url: str): ...
#     def venue_stats(self, window_days=5): ...   # query Unity normalised data
#     def slippage_history(self, venue, days=10): ...
