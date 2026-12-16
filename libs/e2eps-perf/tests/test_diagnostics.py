import logging

import numpy as np
import pytest

from e2eps_perf.diagnostics import ReasonCode, limiting_hop, log_reason_summary, reason_counts, service_reason


def test_limiting_hop_is_the_lowest_sinr() -> None:
    assert limiting_hop([[10.0, 2.0, 5.0], [1.0, 2.0, 3.0]]).tolist() == [1, 0]


def test_service_reason_follows_precedence() -> None:
    result = service_reason(
        path_exists=[False, True, True, True, True],
        fault_active=[True, True, False, False, False],
        hop_down=[True, True, True, False, False],
        modcod_found=[False, False, False, False, True],
    )

    assert result.tolist() == [
        ReasonCode.NO_PATH,
        ReasonCode.FAULT,
        ReasonCode.HOP_DOWN,
        ReasonCode.NO_MODCOD,
        ReasonCode.OK,
    ]


def test_reason_counts_names_codes() -> None:
    assert reason_counts(np.array([0, 0, 4, 5])) == {"OK": 2, "NO_MODCOD": 1, "NOT_SCHEDULED": 1}


def test_log_reason_summary_logs_on_the_library_logger(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="e2eps_perf"):
        counts = log_reason_summary([0, 3], context="step 7")

    assert counts == {"OK": 1, "HOP_DOWN": 1}
    assert "step 7" in caplog.text
