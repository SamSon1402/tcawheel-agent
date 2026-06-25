"""FastMCP server exposing the TCA review toolset.

These four tools are the contract the agent (or any other consumer) calls. The
trading logic lives behind them, so it stays auditable and the agent stays
swappable. This mirrors how Quod's Unity layer exposes normalised data to
downstream consumers.

Run:
    python -m tcawheel.mcp_server                  # stdio (local agent)
    python -m tcawheel.mcp_server --transport sse  # remote agents
"""
from __future__ import annotations

import argparse

from fastmcp import FastMCP

from tcawheel.analytics.allocation import current_allocation, solve_allocation
from tcawheel.analytics.slippage import detect_drift
from tcawheel.data.tca_store import SyntheticTCAStore, TCAStore
from tcawheel.models import ParamChange

mcp = FastMCP("tcawheel")

# INTEGRATION: inject a UnityTCAStore here in production.
store: TCAStore = SyntheticTCAStore()


@mcp.tool()
def get_venue_stats(window_days: int = 5) -> list[dict]:
    """Rolling TCA per routing venue (fill, slippage, latency, reject, alloc)."""
    return [v.model_dump() for v in store.venue_stats(window_days)]


@mcp.tool()
def get_execution_history(venue: str, days: int = 10) -> list[float]:
    """Daily realised slippage (bps) for a venue, oldest first."""
    return store.slippage_history(venue, days)


@mcp.tool()
def detect_slippage_drift(venue: str) -> dict:
    """Flag adverse week-over-week slippage drift for a venue (EWMA + z-score)."""
    history = store.slippage_history(venue)
    return detect_drift(venue, history).model_dump()


@mcp.tool()
def propose_param_change(strategy: str = "EU_lowtouch_wheel") -> dict:
    """Solve the constrained reallocation and return current vs proposed wheel
    plus the concrete parameter changes and projected bps saving."""
    venues = store.venue_stats()
    cur = current_allocation(venues)
    proposed = solve_allocation(venues)

    changes: list[ParamChange] = []
    for v in venues:
        delta = proposed.weights[v.code] - cur.weights[v.code]
        if abs(delta) < 1.0:
            continue
        if delta < 0:
            drift = detect_drift(v.code, store.slippage_history(v.code))
            driver = f"slippage {drift.delta_bps:+.1f} bps WoW, z={drift.zscore}"
            changes.append(ParamChange(action="cut", target=v.code,
                                       description=f"Cut {v.code} {cur.weights[v.code]:.0f}% -> {proposed.weights[v.code]:.0f}%",
                                       driver=driver))
        else:
            driver = f"fill {v.fill_rate:.1f}%, slippage {v.slippage_bps:.1f} bps"
            changes.append(ParamChange(action="raise", target=v.code,
                                       description=f"Raise {v.code} {cur.weights[v.code]:.0f}% -> {proposed.weights[v.code]:.0f}%",
                                       driver=driver))

    saving = round(cur.expected_shortfall_bps - proposed.expected_shortfall_bps, 2)
    return {
        "strategy": strategy,
        "current": cur.model_dump(),
        "proposed": proposed.model_dump(),
        "changes": [c.model_dump() for c in changes],
        "projected_saving_bps": saving,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", default="stdio", choices=["stdio", "sse"])
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.transport == "sse":
        mcp.run(transport="sse", port=args.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
