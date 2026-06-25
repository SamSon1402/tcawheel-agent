"""Constrained reallocation of the routing wheel.

We choose venue weights that minimise expected implementation shortfall while
penalising concentration, subject to best-execution constraints the desk imposes:

    minimise   sum_i w_i * cost_i  +  lambda * sum_i w_i^2     (Herfindahl term)
    s.t.       sum_i w_i = 1
               0 <= w_i <= cap                                 (no over-concentration)

`cost_i` is each venue's blended cost score (slippage + reject penalty - fill
bonus). The quadratic concentration penalty is smooth (unlike a hard
minimum-venue-count rule), so the problem stays convex and SLSQP solves it in
sub-ms while naturally keeping several venues live — which is what a desk wants
for resilience and information leakage control.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from tcawheel.models import Allocation, VenueStats

DEFAULT_CAP = 0.32          # no single venue above 32% of the wheel
CONCENTRATION_LAMBDA = 6.0  # weight on the Herfindahl (diversification) penalty
MIN_VENUE_FLOOR = 0.04      # a venue counts as "live" above 4%


def _expected_shortfall_bps(weights: np.ndarray, costs: np.ndarray) -> float:
    return float(np.dot(weights, costs))


def solve_allocation(
    venues: list[VenueStats],
    cap: float = DEFAULT_CAP,
    concentration_lambda: float = CONCENTRATION_LAMBDA,
) -> Allocation:
    """Return the cost-minimising, diversification-aware allocation."""
    codes = [v.code for v in venues]
    costs = np.array([v.cost_score for v in venues], dtype=float)
    n = len(venues)

    def objective(w: np.ndarray) -> float:
        return _expected_shortfall_bps(w, costs) + concentration_lambda * float(np.dot(w, w))

    def gradient(w: np.ndarray) -> np.ndarray:
        return costs + 2.0 * concentration_lambda * w

    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1.0,
                    "jac": lambda w: np.ones_like(w)}]
    bounds = [(0.0, cap)] * n
    w0 = np.full(n, 1.0 / n)

    result = minimize(
        objective, w0, jac=gradient, method="SLSQP", bounds=bounds,
        constraints=constraints, options={"ftol": 1e-10, "maxiter": 300},
    )
    weights = np.clip(result.x, 0.0, cap)
    weights /= weights.sum()

    return Allocation(
        weights={code: round(float(w) * 100, 1) for code, w in zip(codes, weights)},
        expected_shortfall_bps=round(_expected_shortfall_bps(weights, costs), 2),
    )


def current_allocation(venues: list[VenueStats]) -> Allocation:
    """Wrap the venues' existing weights as an Allocation for before/after diffing."""
    costs = np.array([v.cost_score for v in venues])
    weights = np.array([v.allocation_pct / 100 for v in venues])
    return Allocation(
        weights={v.code: v.allocation_pct for v in venues},
        expected_shortfall_bps=round(float(np.dot(weights, costs)), 2),
    )
