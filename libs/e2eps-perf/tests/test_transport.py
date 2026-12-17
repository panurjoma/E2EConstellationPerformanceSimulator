import numpy as np
import pytest

from e2eps_perf.transport import _as_uses, flow_scale, link_load_bps, link_scale, share_link_capacity

# One step, three flows, two links: flows 0 and 1 cross link 0, flows 1 and 2 cross link 1.
USES = np.array([[[True, False], [True, True], [False, True]]])


def test_as_uses_requires_three_axes() -> None:
    with pytest.raises(ValueError, match="steps, flows, links"):
        _as_uses([[True, False]])


def test_link_load_sums_the_flows_crossing_each_link() -> None:
    assert link_load_bps([[4.0, 6.0, 1.0]], uses=USES) == pytest.approx(np.array([[10.0, 7.0]]))


def test_link_scale_cuts_only_overloaded_links() -> None:
    assert link_scale([[10.0, 5.0, 0.0]], capacity_bps=[5.0, 10.0, 0.0]) == pytest.approx(np.array([[0.5, 1.0, 1.0]]))


def test_link_scale_rejects_negative_capacity() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        link_scale([[1.0]], capacity_bps=[-1.0])


def test_flow_scale_takes_the_smallest_factor_of_its_links() -> None:
    assert flow_scale([[0.5, 0.8]], uses=USES) == pytest.approx(np.array([[0.5, 0.5, 0.8]]))


def test_flow_scale_is_one_for_a_flow_crossing_no_link() -> None:
    assert flow_scale(np.ones((2, 0)), uses=np.zeros((2, 1, 0), dtype=bool)) == pytest.approx(np.array([[1.0], [1.0]]))


def test_share_link_capacity_keeps_every_link_within_capacity() -> None:
    flow = np.array([[4.0, 6.0, 1.0]])
    capacity = np.array([5.0, 10.0])

    scale = share_link_capacity(flow, uses=USES, capacity_bps=capacity)

    assert scale == pytest.approx(np.array([[0.5, 0.5, 1.0]]))
    assert np.all(link_load_bps(flow * scale, uses=USES) <= capacity)


def test_share_link_capacity_leaves_flows_unchanged_below_capacity() -> None:
    assert share_link_capacity([[1.0, 1.0, 1.0]], uses=USES, capacity_bps=[5.0, 5.0]) == pytest.approx(
        np.array([[1.0, 1.0, 1.0]])
    )
