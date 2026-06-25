"""Domain models — the vocabulary shared by the data, analytics, MCP and agent layers.

Everything the agent reasons over is a typed object, so a recommendation can
always be traced back to the numbers that produced it.
"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class VenueType(StrEnum):
    LIT = "lit"
    DARK = "dark"
    PERIODIC = "periodic"


class VenueStats(BaseModel):
    """Five-day rolling TCA for a single routing venue."""

    code: str                       # e.g. "XLON", "TRQX"
    name: str
    venue_type: VenueType = VenueType.LIT
    allocation_pct: float           # current share of the wheel, 0-100
    fill_rate: float                # % of routed qty filled
    slippage_bps: float             # realised vs arrival mid
    latency_ms: float
    reject_rate: float              # % of child orders rejected
    notional_traded: float          # EUR over the window

    @property
    def cost_score(self) -> float:
        """Lower is better. Used as the per-venue cost in the allocation objective."""
        return self.slippage_bps + 0.5 * self.reject_rate - 0.3 * (self.fill_rate - 85.0) / 10.0


class SlippageDrift(BaseModel):
    """Output of week-over-week drift detection for one venue."""

    venue: str
    slippage_now_bps: float
    slippage_baseline_bps: float
    delta_bps: float
    zscore: float
    is_adverse: bool                # drift is both adverse AND statistically significant


class ParamChange(BaseModel):
    action: str                     # "cut" | "raise" | "set"
    target: str                     # venue code or parameter name
    description: str
    driver: str                     # the numeric reason, e.g. "slippage +1.7 bps WoW, z=2.4"


class Allocation(BaseModel):
    weights: dict[str, float]       # venue code -> share (0-100), sums to 100
    expected_shortfall_bps: float


class ReviewResult(BaseModel):
    strategy: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    current: Allocation
    proposed: Allocation
    drifts: list[SlippageDrift]
    changes: list[ParamChange]
    projected_saving_bps: float
    narrative: str                  # the agent's plain-English explanation

    @property
    def saving_is_material(self) -> bool:
        return self.projected_saving_bps >= 1.0
