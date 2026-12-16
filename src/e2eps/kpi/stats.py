"""Generic statistics over time series (pure numpy). Axis 0 is the time step; masks select the valid samples."""

import warnings
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray

from e2eps_perf.units import FloatArray

DEFAULT_PERCENTILES = (5.0, 50.0, 95.0, 99.0)


def masked_percentiles(values: ArrayLike, *, valid: ArrayLike, q: ArrayLike = DEFAULT_PERCENTILES) -> FloatArray:
    """Percentiles over axis 0 of the valid samples, shape (len(q), *trailing); NaN where none is valid."""
    data = np.where(np.asarray(valid, dtype=np.bool_), np.asarray(values, dtype=np.float64), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.asarray(np.nanpercentile(data, np.asarray(q, dtype=np.float64), axis=0), dtype=np.float64)


def masked_mean(values: ArrayLike, *, valid: ArrayLike) -> float:
    """Mean of the valid samples over all axes; NaN when none is valid."""
    mask = np.asarray(valid, dtype=np.bool_)
    count = int(mask.sum())
    if count == 0:
        return float("nan")
    return float(np.where(mask, np.asarray(values, dtype=np.float64), 0.0).sum() / count)


def outage_runs(down: ArrayLike) -> NDArray[np.int64]:
    """Lengths in steps of the runs of consecutive ``True`` samples of a 1-D series."""
    padded = np.concatenate(([0], np.asarray(down, dtype=np.int8), [0]))
    edges = np.diff(padded)
    return (np.flatnonzero(edges == -1) - np.flatnonzero(edges == 1)).astype(np.int64)


class OutageStats(NamedTuple):
    events: int
    mean_s: float
    max_s: float
    mtbo_s: float


def outage_stats(*, available: ArrayLike, scheduled: ArrayLike, step_s: float) -> OutageStats:
    """Outages of a 1-D series: runs of scheduled, unavailable steps (unscheduled steps end a run).

    The mean time between outages is the available time over the outage count (``inf`` without outages).
    """
    up = np.asarray(available, dtype=np.bool_)
    planned = np.asarray(scheduled, dtype=np.bool_)
    runs = outage_runs(planned & ~up) * step_s
    if runs.size == 0:
        return OutageStats(events=0, mean_s=0.0, max_s=0.0, mtbo_s=float("inf"))
    up_s = float((planned & up).sum()) * step_s
    return OutageStats(events=int(runs.size), mean_s=float(runs.mean()), max_s=float(runs.max()), mtbo_s=up_s / runs.size)


def switch_count(serving: ArrayLike, *, served: ArrayLike) -> int:
    """Changes of the serving index between consecutive served samples of a 1-D series; outages are skipped."""
    indices = np.asarray(serving)[np.asarray(served, dtype=np.bool_)]
    return int(np.count_nonzero(np.diff(indices)))


def mean_abs_change(values: ArrayLike, *, valid: ArrayLike) -> float:
    """Mean absolute change between consecutive steps where both are valid, pooled over trailing axes."""
    data = np.asarray(values, dtype=np.float64)
    mask = np.asarray(valid, dtype=np.bool_)
    both = mask[1:] & mask[:-1]
    change = np.abs(np.diff(np.where(mask, data, 0.0), axis=0))
    return masked_mean(change, valid=both)


def jain_index(values: ArrayLike) -> float:
    """Jain's fairness index ``(sum x)^2 / (n sum x^2)``, in [1/n, 1]; NaN when empty or all zero."""
    data = np.asarray(values, dtype=np.float64).ravel()
    squares = float((data**2).sum())
    if data.size == 0 or squares == 0.0:
        return float("nan")
    return float(data.sum() ** 2 / (data.size * squares))


def ratio(numerator: float, denominator: float) -> float:
    """``numerator / denominator``, NaN when the denominator is 0."""
    return numerator / denominator if denominator > 0 else float("nan")
