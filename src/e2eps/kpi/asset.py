"""Asset utilisation statistics (pure numpy): use of a resource against its capacity (ADR-E2EPS-030).

``used`` has shape (steps, members), one column per interface pooled together, and ``capacity`` has shape (members,)
with NaN where the capacity is unknown. Every step of the run counts; idle steps carry 0.
"""

from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike

from e2eps_perf.sinr import BoolArray
from e2eps_perf.units import FloatArray

OVER_CAPACITY_TOLERANCE = 1e-9


class UsageStats(NamedTuple):
    """Used amount and utilisation (used / capacity) over the steps; NaN where the capacity is unknown or 0."""

    capacity: float
    used_mean: float
    used_peak: float
    used_p95: float
    utilisation_mean: float
    utilisation_peak: float
    utilisation_p95: float
    over_capacity_fraction: float


def _as_usage(used: ArrayLike, capacity: ArrayLike) -> tuple[FloatArray, FloatArray]:
    load = np.asarray(used, dtype=np.float64)
    cap = np.asarray(capacity, dtype=np.float64)
    if load.ndim != 2 or cap.shape != (load.shape[1],):
        raise ValueError("used must have shape (steps, members) and capacity shape (members,)")
    if load.shape[0] == 0:
        raise ValueError("used needs at least one step")
    return load, cap


def pooled_utilisation(used: ArrayLike, *, capacity: ArrayLike) -> FloatArray:
    """Ratio of sums at each step over the members with a known capacity, shape (steps,); NaN when their capacity is 0."""
    load, cap = _as_usage(used, capacity)
    known = np.isfinite(cap)
    total = float(cap[known].sum())
    if total <= 0.0:
        return np.full(load.shape[0], np.nan)
    return np.asarray(load[:, known].sum(axis=1) / total, dtype=np.float64)


def over_capacity(used: ArrayLike, *, capacity: ArrayLike) -> BoolArray:
    """Steps where any member with a known capacity uses more than it, shape (steps,)."""
    load, cap = _as_usage(used, capacity)
    known = np.isfinite(cap)
    limit = cap[known] * (1.0 + OVER_CAPACITY_TOLERANCE)
    return np.asarray((load[:, known] > limit).any(axis=1), dtype=np.bool_)


def usage_stats(used: ArrayLike, *, capacity: ArrayLike) -> UsageStats:
    """Mean, peak and p95 of the pooled use and utilisation, and the share of steps a member is over its capacity.

    With no known capacity, the utilisation and the over-capacity share are NaN and only the use is reported.
    """
    load, cap = _as_usage(used, capacity)
    total = load.sum(axis=1)
    known = np.isfinite(cap)
    ratio = pooled_utilisation(load, capacity=cap)
    defined = bool(np.isfinite(ratio).all())
    nan = float("nan")
    return UsageStats(
        capacity=float(cap[known].sum()) if known.any() else nan,
        used_mean=float(total.mean()),
        used_peak=float(total.max()),
        used_p95=float(np.percentile(total, 95.0)),
        utilisation_mean=float(ratio.mean()) if defined else nan,
        utilisation_peak=float(ratio.max()) if defined else nan,
        utilisation_p95=float(np.percentile(ratio, 95.0)) if defined else nan,
        over_capacity_fraction=float(over_capacity(load, capacity=cap).mean()) if known.any() else nan,
    )
