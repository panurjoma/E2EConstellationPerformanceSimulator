"""SINR per hop and end-to-end combination for transparent and regenerative payloads (ADR-E2EPS-017).

Conventions: all powers and ratios are linear. The last array axis is the hop axis. A hop that is unavailable
has SINR 0, which propagates through a transparent chain as 0 (no service).
"""

from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray

from e2eps_perf.units import FloatArray, _as_float_array

BoolArray = NDArray[np.bool_]


class SegmentSinr(NamedTuple):
    """SINR of each regenerative segment of a path.

    ``sinr[..., s]`` is the end-to-end SINR of segment ``s``; ``valid[..., s]`` is False for padding segments
    (a path with fewer regenerative nodes than hops).
    """

    sinr: FloatArray
    valid: BoolArray


def hop_sinr_linear(*, carrier_w: ArrayLike, noise_w: ArrayLike, interference_w: ArrayLike) -> FloatArray:
    """Return C/(N+I) per hop. No noise and no interference gives ``inf``; no carrier power gives 0."""
    carrier = _as_float_array(carrier_w)
    denominator = _as_float_array(noise_w) + _as_float_array(interference_w)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = carrier / denominator
    return np.where(denominator > 0.0, ratio, np.where(carrier > 0.0, np.inf, 0.0))


def _inverse(values: FloatArray) -> FloatArray:
    """Return 1/values with 1/0 = inf and 1/inf = 0."""
    with np.errstate(divide="ignore"):
        return np.divide(1.0, values)


def combine_transparent(hop_sinr: ArrayLike, *, axis: int = -1) -> FloatArray:
    """Combine hops of a transparent chain: 1/SINR_total = sum of 1/SINR_hop."""
    inverse_total = _inverse(_as_float_array(hop_sinr)).sum(axis=axis)
    return _inverse(inverse_total)


def _segment_index(regenerates_after: BoolArray) -> NDArray[np.int64]:
    """Index of the regenerative segment each hop belongs to (number of regenerating nodes before the hop)."""
    cumulative = np.cumsum(regenerates_after, axis=-1)
    return np.concatenate([np.zeros_like(cumulative[..., :1]), cumulative[..., :-1]], axis=-1).astype(np.int64)


def segment_sinr(hop_sinr: ArrayLike, *, regenerates_after: ArrayLike) -> SegmentSinr:
    """Split a path at regenerative nodes and combine each transparent segment.

    ``regenerates_after[..., i]`` is True when the node at the end of hop ``i`` regenerates the signal; the value
    for the last hop is ignored. A regenerative node starts a new, independent chain.
    """
    sinr = _as_float_array(hop_sinr)
    regenerates = np.asarray(regenerates_after, dtype=np.bool_)
    if sinr.shape != regenerates.shape:
        raise ValueError(f"hop_sinr {sinr.shape} and regenerates_after {regenerates.shape} must have the same shape")
    index = _segment_index(regenerates)
    inverse = _inverse(sinr)
    hops = sinr.shape[-1]
    combined = np.empty(sinr.shape, dtype=np.float64)
    valid = np.empty(sinr.shape, dtype=np.bool_)
    for segment in range(hops):
        in_segment = index == segment
        combined[..., segment] = _inverse(np.where(in_segment, inverse, 0.0).sum(axis=-1))
        valid[..., segment] = in_segment.any(axis=-1)
    return SegmentSinr(sinr=np.where(valid, combined, np.nan), valid=valid)


def combine_frame_error(frame_error_rate: ArrayLike, *, valid: ArrayLike | None = None, axis: int = -1) -> FloatArray:
    """Combine independent segments: FER_total = 1 - prod(1 - FER_segment). Segments with ``valid`` False are ignored."""
    fer = _as_float_array(frame_error_rate)
    if valid is not None:
        fer = np.where(np.asarray(valid, dtype=np.bool_), fer, 0.0)
    return 1.0 - np.prod(1.0 - fer, axis=axis)
