"""Behavioural tests for the weekly-build post-generation title gate.

The deterministic product title only exists after assembly (it is the
template ``meta.json`` name, or the AI ``content.json`` title on the AI
path), so the prepare-stage candidate check cannot see it. The publish
job must therefore re-check the assembled ``meta.json`` title against
the active catalog before the catalog is updated or anything is
committed. These tests extract the gate step's run script from the
workflow and execute it against fixture catalogs/meta files.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/weekly-build.yml"
GATE_STEP = "Check generated product title uniqueness"


def _publish_section() -> str:
    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index("\n  publish:\n")
    end = text.index("\n  notify:\n", start)
    return text[start:end]


def _step_block(section: str, name: str) -> str:
    marker = f"- name: {name}"
    start = section.index(marker)
    nxt = section.find("\n      - name:", start + len(marker))
    return section[start:] if nxt == -1 else section[start:nxt]


def _run_script(block: str) -> str:
    lines = block.splitlines()
    run_idx = next(i for i, line in enumerate(lines) if line.strip() == "run: |")
    script_lines = []
    for line in lines[run_idx + 1:]:
        script_lines.append(line[10:] if line.startswith(" " * 10) else line.lstrip())
    return "\n".join(script_lines).strip("\n")


def _gate_script() -> str:
    return _run_script(_step_block(_publish_section(), GATE_STEP))


def _run_gate(tmp_path: Path, title: str, template: str = "landing-page"):
    # Fixture repo: real uniqueness script, a small active catalog, and
    # an assembled product meta.json carrying the candidate title.
    (tmp_path / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts/check_product_uniqueness.py", tmp_path / "scripts/")
    catalog = {
        "products": [
            {
                "week": "2026-W50",
                "title": "حاسبة بسيطة",
                "template": "calculator",
                "generated_at": "2026-12-07T22:29:06Z",
            },
            {
                "week": "2026-W49",
                "title": "متتبع العادات الأسبوعي",
                "template": "weekly-tracker",
                "generated_at": "2026-11-30T22:02:31Z",
            },
        ]
    }
    (tmp_path / "catalog").mkdir(parents=True)
    (tmp_path / "catalog/index.json").write_text(
        json.dumps(catalog, ensure_ascii=False), encoding="utf-8"
    )
    target = tmp_path / "products/weekly/2026-W51"
    target.mkdir(parents=True)
    (target / "meta.json").write_text(
        json.dumps({"week": "2026-W51", "title": title}, ensure_ascii=False),
        encoding="utf-8",
    )
    env = {**os.environ, "TARGET": str(target), "TEMPLATE": template}
    env.pop("GENERATED_TITLE", None)
    return subprocess.run(
        ["bash", "-c", _gate_script()],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_gate_sits_after_assembly_and_before_catalog_update_and_commit():
    section = _publish_section()
    assemble = section.index("- name: Assemble product files")
    gate = section.index(f"- name: {GATE_STEP}")
    catalog_update = section.index("- name: Update catalog")
    commit = section.index("- name: Commit and push")
    assert assemble < gate < catalog_update < commit


def test_gate_is_hard_and_reads_assembled_meta_title():
    block = _step_block(_publish_section(), GATE_STEP)
    assert not any(line.strip().startswith("continue-on-error:") for line in block.splitlines())
    assert "meta.json" in block
    assert "check_product_uniqueness.py" in block
    assert "--candidate-title" in block
    assert "--candidate-template" in block


def test_gate_rejects_duplicate_generated_title(tmp_path: Path):
    result = _run_gate(tmp_path, "حاسبة بسيطة")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "duplicates active product 2026-W50" in result.stderr


def test_gate_rejects_arabic_variant_of_active_title(tmp_path: Path):
    # حاسبه بسيطه normalizes to the same title as حاسبة بسيطة.
    result = _run_gate(tmp_path, "حاسبه بسيطه")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "duplicates active product" in result.stderr


def test_gate_allows_unique_generated_title(tmp_path: Path):
    result = _run_gate(tmp_path, "منصة اشتراكات للمدربين المستقلين")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "passed" in result.stdout


def test_gate_rejects_empty_generated_title(tmp_path: Path):
    result = _run_gate(tmp_path, "")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "generated product title is empty" in result.stdout + result.stderr


def test_gate_rejects_recent_template_repeat(tmp_path: Path):
    result = _run_gate(
        tmp_path, "منصة اشتراكات للمدربين المستقلين", template="calculator"
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "repeats one of the two most recent" in result.stderr
