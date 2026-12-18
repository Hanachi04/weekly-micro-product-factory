"""Regression test: every active catalog product's HTML <title> must
match its catalog title.

Historical products generated before the PR #16 title fix kept the
template's generic <title> (e.g. "صفحة هبوط بسيطة") while their
catalog/content/<h1> title was the real product title. This test
fails on any such mismatch so the tab title cannot drift again.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "index.json"
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def test_catalog_tab_titles_match_catalog_titles():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    products = catalog["products"]
    assert products, "catalog must contain active products"
    mismatches = []
    for product in products:
        html_path = ROOT / product["path"] / "index.html"
        assert html_path.is_file(), f"missing product page: {html_path}"
        match = TITLE_RE.search(html_path.read_text(encoding="utf-8"))
        tab_title = match.group(1).strip() if match else ""
        if tab_title != product["title"]:
            mismatches.append(
                f"{product['path']}: tab title {tab_title!r} != catalog title {product['title']!r}"
            )
    assert not mismatches, "catalog/tab title mismatches:\n" + "\n".join(mismatches)
