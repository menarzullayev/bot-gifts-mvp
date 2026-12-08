"""Pure helpers and file scans must match the golden record captured before the move (0008.17)."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.characterization.scenarios import run_with_tmp

GOLDEN = Path(__file__).with_name("golden.json")
EXPECTED: dict[str, Any] = json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.mark.parametrize("scenario", sorted(EXPECTED))
def test_scenario_matches_golden(scenario: str) -> None:
    actual = json.loads(json.dumps(run_with_tmp(), ensure_ascii=False, sort_keys=True))
    assert actual[scenario] == EXPECTED[scenario]
