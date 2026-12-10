"""Regression tests for weekly-build template_name input contract.

Why `auto` must exist:
- A `choice` input in the GitHub UI always sends one of its options;
  it cannot be empty. The old default was `calculator`, so every manual
  dispatch sent the explicit string `calculator` and the diversity gate
  blocked it whenever the last two products used `calculator`
  (true for W49/W50 after the 7 Dec build).
- `default: auto` gives manual runs a safe non-recent random pick,
  while still letting a person force a named template.
- Scheduled runs have no inputs (empty), which must keep the same
  random non-recent behavior; `auto` and "" share that path.
"""
import pathlib

WORKFLOW = (
    pathlib.Path(__file__).resolve().parents[1]
    / ".github"
    / "workflows"
    / "weekly-build.yml"
)


def _text():
    return WORKFLOW.read_text(encoding="utf-8")


def _template_block():
    text = _text()
    start = text.find("      template_name:")
    assert start != -1, "template_name input missing"
    # The block ends at the next input at the same indent.
    end = text.find("\n      enable_ai:", start)
    assert end != -1, "template_name block end not found"
    return text[start:end]


def test_template_name_defaults_to_auto_and_lists_all_templates():
    block = _template_block()
    assert "type: choice" in block
    assert "default: auto" in block
    assert "default: calculator" not in block
    for opt in ("auto", "calculator", "landing-page", "weekly-tracker"):
        assert f"- {opt}" in block, f"missing option {opt}"


def test_auto_is_an_explicit_option_not_an_empty_default():
    # GitHub requires choice defaults to be one of the options, and the
    # UI defaults to the first option when none is given — so an empty
    # default alone would not reliably give an empty dispatch value.
    block = _template_block()
    assert "- auto" in block
    assert "default: auto" in block


def test_choose_template_treats_auto_as_random_and_gates_only_named():
    text = _text()
    assert 'EXPLICIT_TEMPLATE' in text
    assert '[ "$INPUT_TEMPLATE" != "auto" ]' in text
    assert '[ -n "$EXPLICIT_TEMPLATE" ]' in text
    # The diversity gate must use the explicit value, not the raw input,
    # or `auto` would be checked against template directories and fail.
    assert '[ -n "$EXPLICIT_TEMPLATE" ] && printf' in text
    assert 'Random non-recent template' in text


def test_weekly_build_still_has_schedule_and_dispatch_triggers():
    text = _text()
    assert "cron: '0 9 * * 1'" in text
    assert "workflow_dispatch:" in text
    assert "github.event.inputs.template_name" in text
