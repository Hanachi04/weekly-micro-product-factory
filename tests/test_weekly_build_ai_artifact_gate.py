"""Weekly-build AI artifact gates must allow the scheduled AI path.

On a schedule run, prepare sets use_ai=true when a community idea was
selected, and smart-agents uploads its outputs as the agent-outputs
artifact. The build, validate and publish jobs must therefore download
that artifact on schedule runs too, not only on workflow_dispatch.
These tests extract each step condition from the workflow and evaluate
it for the relevant event / use_ai combinations.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/weekly-build.yml"

BUILD_DOWNLOAD = "Download AI artifacts"
VALIDATE_DOWNLOAD = "Download AI for soft checks"
VALIDATE_REVIEW = "AI soft quality review"
PUBLISH_DOWNLOAD = "Download AI artifacts for publish"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _job_section(start_marker: str, end_marker: str) -> str:
    text = _text()
    start = text.index(start_marker)
    end = text.index(end_marker, start)
    return text[start:end]


def _build_section() -> str:
    return _job_section("\n  build:\n", "\n  validate:\n")


def _validate_section() -> str:
    return _job_section("\n  validate:\n", "\n  publish:\n")


def _publish_section() -> str:
    return _job_section("\n  publish:\n", "\n  notify:\n")


def _step_block(section: str, name: str) -> str:
    marker = f"- name: {name}"
    start = section.index(marker)
    nxt = section.find("\n      - name:", start + len(marker))
    return section[start:] if nxt == -1 else section[start:nxt]


def _condition(block: str) -> str:
    for line in block.splitlines():
        stripped = line.strip()
        if stripped.startswith("if:"):
            expr = stripped[3:].strip()
            assert expr.startswith("${{") and expr.endswith("}}"), expr
            return expr[3:-2].strip()
    raise AssertionError("step has no if condition")


def _evaluate(condition: str, event: str, use_ai: str, smart_result: str = "success") -> bool:
    expr = condition
    expr = expr.replace("needs.prepare.outputs.use_ai", "USE_AI")
    expr = expr.replace("needs.smart-agents.result", "SMART_RESULT")
    expr = expr.replace("github.event_name", "EVENT")
    expr = expr.replace("&&", " and ").replace("||", " or ")
    env = {"EVENT": event, "USE_AI": use_ai, "SMART_RESULT": smart_result}
    return bool(eval(expr, {"__builtins__": {}}, env))


def test_build_download_allows_scheduled_ai_path():
    cond = _condition(_step_block(_build_section(), BUILD_DOWNLOAD))
    assert _evaluate(cond, "schedule", "true", "success") is True
    assert _evaluate(cond, "workflow_dispatch", "true", "success") is True
    assert _evaluate(cond, "schedule", "false", "success") is False
    assert _evaluate(cond, "workflow_dispatch", "false", "success") is False
    assert _evaluate(cond, "schedule", "true", "skipped") is False
    assert _evaluate(cond, "schedule", "true", "failure") is False


def test_publish_download_allows_scheduled_ai_path():
    cond = _condition(_step_block(_publish_section(), PUBLISH_DOWNLOAD))
    assert _evaluate(cond, "schedule", "true") is True
    assert _evaluate(cond, "workflow_dispatch", "true") is True
    assert _evaluate(cond, "schedule", "false") is False
    assert _evaluate(cond, "workflow_dispatch", "false") is False


def test_validate_soft_checks_follow_same_gate():
    section = _validate_section()
    for step in (VALIDATE_DOWNLOAD, VALIDATE_REVIEW):
        cond = _condition(_step_block(section, step))
        assert _evaluate(cond, "schedule", "true") is True, step
        assert _evaluate(cond, "workflow_dispatch", "true") is True, step
        assert _evaluate(cond, "schedule", "false") is False, step


def test_download_steps_still_fetch_agent_outputs_artifact():
    cases = (
        (_build_section(), BUILD_DOWNLOAD),
        (_validate_section(), VALIDATE_DOWNLOAD),
        (_publish_section(), PUBLISH_DOWNLOAD),
    )
    for section, step in cases:
        block = _step_block(section, step)
        assert "actions/download-artifact@" in block, step
        assert "agent-outputs-${{ needs.prepare.outputs.week_id }}" in block, step


def test_no_manual_only_ai_gate_remains():
    text = _text()
    manual_only = "github.event_name == 'workflow_dispatch' && needs.prepare.outputs.use_ai"
    assert manual_only not in text
    for section, step in (
        (_build_section(), BUILD_DOWNLOAD),
        (_validate_section(), VALIDATE_DOWNLOAD),
        (_validate_section(), VALIDATE_REVIEW),
        (_publish_section(), PUBLISH_DOWNLOAD),
    ):
        cond = _condition(_step_block(section, step))
        assert "github.event_name == 'schedule'" in cond, step
        assert "github.event_name == 'workflow_dispatch'" in cond, step
        assert "needs.prepare.outputs.use_ai == 'true'" in cond, step
