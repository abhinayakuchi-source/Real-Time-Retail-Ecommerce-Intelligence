import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from run_pipeline import build_plan  # noqa: E402


def test_default_plan_order_and_scripts_exist():
    plan = build_plan()
    names = [s[0] for s in plan]
    assert names[:5] == ["ddl", "raw", "staging", "core", "analytics"]
    assert names[-2:] == ["dictionary", "results"]
    assert "scripts/run_incremental.py" in [s[1] for s in plan]
    for _, script, _ in plan:
        assert (SCRIPTS.parent / script).is_file(), script


def test_full_and_optional_steps():
    assert "scripts/load_raw.py" in [s[1] for s in build_plan(full=True)]
    names = [s[0] for s in build_plan(with_fx=True, with_excel=True)]
    assert "fx" in names and "excel" in names


def test_start_step_and_unknown_step():
    assert build_plan(start="core")[0][0] == "core"
    with pytest.raises(ValueError):
        build_plan(start="nope")