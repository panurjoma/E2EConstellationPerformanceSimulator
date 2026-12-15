import numpy as np
import pytest

from e2eps_perf.modcod import (
    NO_MODCOD,
    ModcodTable,
    bits_per_symbol_of,
    link_margin_db,
    make_modcod_table,
    select_modcod,
)


@pytest.fixture
def table() -> ModcodTable:
    return make_modcod_table(required_sinr_db=[-2.0, 4.0, 10.0], bits_per_symbol=[0.5, 1.5, 3.0])


def test_select_modcod_picks_highest_supported(table: ModcodTable) -> None:
    result = select_modcod([-5.0, -2.0, 3.9, 4.0, 15.0], table=table)

    assert result.tolist() == [NO_MODCOD, 0, 0, 1, 2]


def test_select_modcod_applies_implementation_loss(table: ModcodTable) -> None:
    assert select_modcod(4.5, table=table, implementation_loss_db=1.0).item() == 0


def test_select_modcod_nan_has_no_modcod(table: ModcodTable) -> None:
    assert select_modcod(np.nan, table=table).item() == NO_MODCOD


def test_bits_per_symbol_of_is_zero_without_modcod(table: ModcodTable) -> None:
    result = bits_per_symbol_of([NO_MODCOD, 0, 2], table=table)

    assert result.tolist() == [0.0, 0.5, 3.0]


def test_link_margin_is_distance_to_selected_threshold(table: ModcodTable) -> None:
    sinr = np.array([5.0, 12.0])
    index = select_modcod(sinr, table=table)

    assert link_margin_db(sinr, table=table, index=index).tolist() == [1.0, 2.0]


def test_link_margin_without_modcod_is_negative_shortfall(table: ModcodTable) -> None:
    sinr = np.array([-5.0])

    margin = link_margin_db(sinr, table=table, index=select_modcod(sinr, table=table))

    assert margin.tolist() == [-3.0]


@pytest.mark.parametrize(
    ("thresholds", "bits"),
    [([1.0, 1.0], [1.0, 2.0]), ([2.0, 1.0], [1.0, 2.0]), ([1.0, 2.0], [1.0]), ([], [])],
)
def test_modcod_table_rejects_invalid_definitions(thresholds: list[float], bits: list[float]) -> None:
    with pytest.raises(ValueError):
        make_modcod_table(required_sinr_db=thresholds, bits_per_symbol=bits)
