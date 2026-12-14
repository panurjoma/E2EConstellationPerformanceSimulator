"""MODCOD table, selection from SINR and link margin."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from e2eps_perf.units import FloatArray, _as_float_array

NO_MODCOD = -1


@dataclass(frozen=True, eq=False)
class ModcodTable:
    """MODCOD thresholds sorted by increasing required SINR.

    ``required_sinr_db[i]`` is the SINR needed to run MODCOD ``i`` and ``bits_per_symbol[i]`` its net information
    bits per symbol (modulation order times code rate).
    """

    required_sinr_db: FloatArray
    bits_per_symbol: FloatArray

    def __post_init__(self) -> None:
        if self.required_sinr_db.ndim != 1 or self.required_sinr_db.shape != self.bits_per_symbol.shape:
            raise ValueError("required_sinr_db and bits_per_symbol must be 1-D arrays of the same length")
        if self.required_sinr_db.size == 0:
            raise ValueError("a MODCOD table needs at least one entry")
        if np.any(np.diff(self.required_sinr_db) <= 0.0):
            raise ValueError("required_sinr_db must be strictly increasing")


def make_modcod_table(*, required_sinr_db: ArrayLike, bits_per_symbol: ArrayLike) -> ModcodTable:
    return ModcodTable(
        required_sinr_db=_as_float_array(required_sinr_db),
        bits_per_symbol=_as_float_array(bits_per_symbol),
    )


def select_modcod(sinr_db: ArrayLike, *, table: ModcodTable, implementation_loss_db: float = 0.0) -> NDArray[np.int64]:
    """Return the index of the highest MODCOD the SINR supports, or ``NO_MODCOD`` (-1) if none or SINR is NaN."""
    effective = _as_float_array(sinr_db) - implementation_loss_db
    index = np.searchsorted(table.required_sinr_db, effective, side="right") - 1
    return np.where(np.isnan(effective), NO_MODCOD, index).astype(np.int64)


def bits_per_symbol_of(index: ArrayLike, *, table: ModcodTable) -> FloatArray:
    """Return the net bits per symbol of the selected MODCOD, 0 where none is selected."""
    chosen = np.asarray(index, dtype=np.int64)
    return np.where(chosen == NO_MODCOD, 0.0, table.bits_per_symbol[np.maximum(chosen, 0)])


def link_margin_db(
    sinr_db: ArrayLike, *, table: ModcodTable, index: ArrayLike, implementation_loss_db: float = 0.0
) -> FloatArray:
    """Return the margin over the selected MODCOD threshold; with no MODCOD, the (negative) shortfall to the lowest one."""
    chosen = np.maximum(np.asarray(index, dtype=np.int64), 0)
    return _as_float_array(sinr_db) - implementation_loss_db - table.required_sinr_db[chosen]
