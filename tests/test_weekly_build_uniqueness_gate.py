"""Weekly-build must run the catalog guard on every generation path."""
from pathlib import Path

WORKFLOW = Path(__file__).parent.parent / ".github/workflows/weekly-build.yml"


def _text():
    return WORKFLOW.read_text(encoding="utf-8")


def _step_block():
    lines = _text().splitlines()
    start = next(i for i, l in enumerate(lines) if "name: Check candidate uniqueness" in l)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        s = lines[i].strip()
        if s.startswith("- name: ") and not lines[i].startswith("          "):
            end = i
            break
    return "\n".join(lines[start:end])


def test_candidate_step_has_no_title_gate():
    block = _step_block()
    assert "steps.resolve_idea.outputs.idea_title" not in block.split("env:")[0], \
        "uniqueness step must not be gated on idea_title"


def test_candidate_step_runs_catalog_guard_for_deterministic_path():
    block = _step_block()
    assert "check_product_uniqueness.py" in block
    assert '[ -n "$CANDIDATE_TITLE" ]' in block
    assert "python scripts/check_product_uniqueness.py" in block
