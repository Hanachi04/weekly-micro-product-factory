"""Tests for the selective Agency Agents adaptation in docs/agency-agents/."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agents"))

REGISTRY = ROOT / "docs" / "agency-agents" / "agents.json"
ADAPTATION = ROOT / "docs" / "agency-agents" / "ADAPTATION.md"

UPSTREAM_URL = "https://github.com/msitarzewski/agency-agents/"

EXPECTED = {
    "factory-orchestrator": ("Agents Orchestrator", "specialized/agents-orchestrator.md", "coordination"),
    "problem-researcher": ("Trend Researcher", "product/product-trend-researcher.md", "discovery"),
    "product-manager": ("Product Manager", "product/product-manager.md", "decision"),
    "ux-researcher": ("UX Researcher", "design/design-ux-researcher.md", "design"),
    "ui-designer": ("UI Designer", "design/design-ui-designer.md", "design"),
    "frontend-developer": ("Frontend Developer", "engineering/engineering-frontend-developer.md", "build"),
    "backend-architect": ("Backend Architect", "engineering/engineering-backend-architect.md", "build"),
    "reality-checker": ("Reality Checker", "testing/testing-reality-checker.md", "verification"),
    "content-creator": ("Content Creator", "marketing/marketing-content-creator.md", "content"),
    "analytics-reporter": ("Analytics Reporter", "support/support-analytics-reporter.md", "measurement"),
    "support-responder": ("Support Responder", "support/support-support-responder.md", "support"),
    "proposal-strategist": ("Proposal Strategist", "sales/sales-proposal-strategist.md", "commercialization_draft"),
}

UPSTREAM_PATH_RE = re.compile(
    r"^(specialized|product|design|engineering|testing|marketing|support|sales)/[a-z0-9-]+\.md$"
)


def _load() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def test_upstream_attribution_and_license():
    data = _load()
    assert data["schema_version"] == 1
    assert data["upstream"]["repository"] == UPSTREAM_URL
    assert data["upstream"]["license"] == "MIT"


def test_selected_agents_are_exact_and_unique():
    data = _load()
    agents = data["agents"]
    ids = [a["id"] for a in agents]
    assert len(ids) == len(set(ids)) == 12
    assert set(ids) == set(EXPECTED)
    by_id = {a["id"]: a for a in agents}
    for agent_id, (name, path, stage) in EXPECTED.items():
        entry = by_id[agent_id]
        assert entry["upstream_name"] == name
        assert entry["upstream_path"] == path
        assert entry["stage"] == stage
        assert UPSTREAM_PATH_RE.match(entry["upstream_path"]), entry["upstream_path"]


def test_every_agent_is_bilingual():
    data = _load()
    for entry in data["agents"]:
        for field in ("factory_role", "factory_task", "verification"):
            pair = entry[field]
            assert pair["ar"].strip(), (entry["id"], field, "ar")
            assert pair["en"].strip(), (entry["id"], field, "en")
        assert entry["factory_task"]["ar"] != entry["factory_task"]["en"], entry["id"]
        assert entry["verification"]["ar"] != entry["verification"]["en"], entry["id"]
        assert entry["inputs"], entry["id"]
        assert entry["outputs"], entry["id"]


def test_factory_paths_exist():
    data = _load()
    for entry in data["agents"]:
        assert entry["factory_paths"], entry["id"]
        for rel in entry["factory_paths"]:
            assert (ROOT / rel).exists(), (entry["id"], rel)


def test_no_external_send_or_paid_accounts():
    data = _load()
    guardrails = data["guardrails"]
    assert guardrails["external_send"] is False
    assert guardrails["paid_accounts"] is False
    assert guardrails["production_deploy"] is False
    for required in ("external_send", "payment", "production_deploy", "decision_execute"):
        assert required in guardrails["human_approval_required_for"]
    for entry in data["agents"]:
        assert entry["permissions"]["external_send"] is False, entry["id"]
        assert entry["permissions"]["paid_accounts"] is False, entry["id"]


def test_workflow_stages_cover_each_agent_once():
    data = _load()
    staged = [agent_id for stage in data["workflow_stages"] for agent_id in stage["agents"]]
    assert sorted(staged) == sorted(EXPECTED)
    assert len(staged) == len(set(staged))
    by_id = {a["id"]: a for a in data["agents"]}
    for stage in data["workflow_stages"]:
        for agent_id in stage["agents"]:
            assert by_id[agent_id]["stage"] == stage["id"]


def test_adaptation_doc_names_every_agent_and_guardrails():
    doc = ADAPTATION.read_text(encoding="utf-8")
    assert UPSTREAM_URL in doc
    assert "MIT" in doc
    for name, _path, _stage in EXPECTED.values():
        assert name in doc, name
    assert "لا إرسال خارجي" in doc
    assert "No external sending" in doc
    assert "لا حسابات مدفوعة" in doc
    assert "No paid accounts" in doc


def test_readme_links_adaptation():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "./docs/agency-agents/ADAPTATION.md" in readme
