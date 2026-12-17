import json
from pathlib import Path
from typing import Any

import pytest

GOLDEN = Path(__file__).parents[1] / "pipeline" / "golden"


@pytest.fixture
def golden_study() -> dict[str, Any]:
    return {name: json.loads((GOLDEN / f"{name}.json").read_text()) for name in ("scenario", "plan", "time_base")}
