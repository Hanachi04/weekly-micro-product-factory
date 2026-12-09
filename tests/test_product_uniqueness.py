"""Tests for scripts/check_product_uniqueness.py."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_product_uniqueness", ROOT / "scripts" / "check_product_uniqueness.py"
)
assert SPEC and SPEC.loader
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


def test_normalize_title_arabic_and_punctuation():
    assert check.normalize_title("  حاسبة بسيطة!  ") == "حاسبه بسيطه"
    assert check.normalize_title("حاسبة   بسيطة") == check.normalize_title("حاسبه بسيطه")


def test_week_id_collision_is_case_insensitive(tmp_path: Path):
    catalog = {
        "products": [
            {"week": "2026-W48", "path": "products/weekly/2026-W48", "title": "a"},
            {"week": "2026-w48", "path": "products/weekly/2026-w48", "title": "b"},
        ]
    }
    (tmp_path / "products" / "weekly" / "2026-W48").mkdir(parents=True)
    (tmp_path / "products" / "weekly" / "2026-w48").mkdir(parents=True)
    assert check.find_week_id_collisions(catalog, tmp_path) == ["2026-w48"]


def test_candidate_title_duplicate_is_rejected():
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
    errors = check.candidate_errors(catalog, "حاسبة بسيطة", "landing-page")
    assert any("duplicates active product" in error for error in errors)
    assert check.candidate_errors(catalog, "منتج جديد تمامًا", "landing-page") == []


def test_candidate_template_repeats_recent_products():
    catalog = {
        "products": [
            {
                "week": "2026-W50",
                "title": "أ",
                "template": "calculator",
                "generated_at": "2026-12-07T22:29:06Z",
            },
            {
                "week": "2026-W49",
                "title": "ب",
                "template": "calculator",
                "generated_at": "2026-11-30T22:02:31Z",
            },
            {
                "week": "2026-W48",
                "title": "ج",
                "template": "landing-page",
                "generated_at": "2026-11-23T20:53:08Z",
            },
        ]
    }
    errors = check.candidate_errors(catalog, "منتج جديد تمامًا", "calculator")
    assert any("repeats one of the two most recent" in error for error in errors)


def test_current_catalog_has_no_week_id_collision():
    catalog = json.loads((ROOT / "catalog" / "index.json").read_text(encoding="utf-8"))
    assert check.find_week_id_collisions(catalog) == []
