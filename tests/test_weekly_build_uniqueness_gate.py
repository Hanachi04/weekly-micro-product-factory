"""Weekly-build must run the catalog guard on every generation path."""
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).parent.parent / ".github/workflows/weekly-build.yml"


def _prepare_steps():
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return doc["jobs"]["prepare"]["steps"]


def test_candidate_step_has_no_title_gate():
    step = next(s for s in _prepare_steps() if s.get("name") == "Check candidate uniqueness")
    assert "if" not in step, "uniqueness step must not be gated on idea_title"


def test_candidate_step_runs_catalog_guard_for_deterministic_path():
    step = next(s for s in _prepare_steps() if s.get("name") == "Check candidate uniqueness")
    run = step["run"]
    assert "check_product_uniqueness.py" in run
    assert "[ -n \"$CANDIDATE_TITLE\" ]" in run
    assert "python scripts/check_product_uniqueness.py" in run
