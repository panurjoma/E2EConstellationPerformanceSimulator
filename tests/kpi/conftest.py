import numpy as np
import pytest

from e2eps.kpi.service import ServiceGroup

T, F = True, False


@pytest.fixture
def group() -> ServiceGroup:
    """Two terminals over four 10 s steps: ``a`` has an outage at step 2 and a backup at step 3; ``b`` is scheduled
    for the first two steps only."""
    inf, nan = np.inf, np.nan
    return ServiceGroup(
        throughput_bps=np.array([[10.0, 5.0], [10.0, 5.0], [0.0, 5.0], [4.0, 5.0]]),
        goodput_bps=np.array([[9.0, 5.0], [9.0, 5.0], [0.0, 5.0], [4.0, 5.0]]),
        demand_bps=np.array([[10.0, 5.0]] * 4),
        capacity_bps=np.array([[20.0, 10.0], [20.0, 10.0], [0.0, 10.0], [8.0, 10.0]]),
        delay_s=np.array([[0.1, 0.3], [0.2, 0.3], [inf, 0.3], [0.1, 0.3]]),
        sinr_db=np.array([[10.0, 8.0], [12.0, 8.0], [nan, 8.0], [6.0, 8.0]]),
        margin_db=np.array([[2.0, 3.0], [4.0, 3.0], [nan, 3.0], [1.0, 3.0]]),
        modcod_index=np.array([[1, 1], [2, 1], [-1, 1], [0, 1]]),
        serving_path=np.array([[0, 0], [0, 0], [-1, 0], [1, 0]]),
        available=np.array([[T, T], [T, T], [F, T], [T, T]]),
        scheduled=np.array([[T, T], [T, T], [T, F], [T, F]]),
        bandwidth_hz=np.array([10.0, 10.0]),
    )
