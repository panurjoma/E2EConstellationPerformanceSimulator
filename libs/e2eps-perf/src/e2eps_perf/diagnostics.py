"""Diagnostics returned next to results, and per-call logging on the ``e2eps_perf`` logger.

The library configures no handlers; the host application decides where logs go (ADR-E2EPS-019).
"""

import logging
from enum import IntEnum

import numpy as np
from numpy.typing import ArrayLike, NDArray

LOGGER = logging.getLogger("e2eps_perf")


class ReasonCode(IntEnum):
    """Why a carrier has no service at a step; when several causes apply, the first in this order is reported.

    ``NOT_SCHEDULED`` marks steps where the carrier is not assigned to the terminal at all, so it is not an outage.
    """

    OK = 0
    NO_PATH = 1
    FAULT = 2
    HOP_DOWN = 3
    NO_MODCOD = 4
    NOT_SCHEDULED = 5


def limiting_hop(hop_sinr: ArrayLike, *, axis: int = -1) -> NDArray[np.int64]:
    """Return the index of the hop with the lowest SINR, which dominates a transparent chain."""
    return np.argmin(np.asarray(hop_sinr, dtype=np.float64), axis=axis).astype(np.int64)


def service_reason(
    *, path_exists: ArrayLike, fault_active: ArrayLike, hop_down: ArrayLike, modcod_found: ArrayLike
) -> NDArray[np.int64]:
    """Return a ReasonCode per carrier and step, taking the first applicable cause."""
    exists = np.asarray(path_exists, dtype=np.bool_)
    fault = np.asarray(fault_active, dtype=np.bool_)
    down = np.asarray(hop_down, dtype=np.bool_)
    found = np.asarray(modcod_found, dtype=np.bool_)
    return np.select(
        [~exists, fault, down, ~found],
        [ReasonCode.NO_PATH, ReasonCode.FAULT, ReasonCode.HOP_DOWN, ReasonCode.NO_MODCOD],
        default=ReasonCode.OK,
    ).astype(np.int64)


def reason_counts(reasons: ArrayLike) -> dict[str, int]:
    """Count samples per ReasonCode name (zeros omitted)."""
    values, counts = np.unique(np.asarray(reasons, dtype=np.int64), return_counts=True)
    return {ReasonCode(int(value)).name: int(count) for value, count in zip(values, counts, strict=True)}


def log_reason_summary(reasons: ArrayLike, *, context: str) -> dict[str, int]:
    """Log one debug line with the reason counts of a call and return them."""
    counts = reason_counts(reasons)
    LOGGER.debug("%s: service reasons %s", context, counts)
    return counts
