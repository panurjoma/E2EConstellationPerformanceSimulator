import time

import numpy as np

from e2eps_perf.modcod import make_modcod_table, select_modcod
from e2eps_perf.sinr import hop_sinr_linear, segment_sinr
from e2eps_perf.units import linear_to_db


def test_pipeline_handles_a_million_hop_samples_quickly() -> None:
    rng = np.random.default_rng(0)
    shape = (1000, 250, 4)
    table = make_modcod_table(required_sinr_db=[-2.0, 4.0, 10.0], bits_per_symbol=[0.5, 1.5, 3.0])
    regenerates = np.zeros(shape, dtype=bool)
    regenerates[..., 1] = True

    start = time.perf_counter()
    hop = hop_sinr_linear(carrier_w=rng.uniform(1.0, 100.0, shape), noise_w=np.ones(shape), interference_w=np.zeros(shape))
    segments = segment_sinr(hop, regenerates_after=regenerates)
    index = select_modcod(linear_to_db(segments.sinr), table=table)
    elapsed = time.perf_counter() - start

    assert index.shape == shape
    assert elapsed < 5.0
