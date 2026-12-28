"""W53 detective logic game: catalog wiring, local-only page, and the
unique-solution guarantee of the in-page pure core.

The game core ships inside the page as <script id="detective-core"> and is
pure (no DOM), so this test extracts it and runs it under Node when Node is
available. Every generated case must have exactly one distinct
(culprit, weapon, location) triple consistent with its clues, in both
languages' phrasing.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT / "products" / "weekly" / "2026-W53"
PAGE = PRODUCT / "index.html"
TITLE = "من قتل؟ محقق"


def _page() -> str:
    return PAGE.read_text(encoding="utf-8")


def test_w53_catalog_meta_and_title_agree():
    catalog = json.loads((ROOT / "catalog" / "index.json").read_text(encoding="utf-8"))
    entries = [p for p in catalog["products"] if p.get("week") == "2026-W53"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["title"] == TITLE
    assert entry["path"] == "products/weekly/2026-W53"
    assert entry["template"] == "detective-grid-game"
    assert catalog["total_count"] == len(catalog["products"])
    titles = [p["title"] for p in catalog["products"]]
    assert len(set(titles)) == len(titles), "catalog titles must stay unique"
    meta = json.loads((PRODUCT / "meta.json").read_text(encoding="utf-8"))
    assert meta["week"] == "2026-W53"
    assert meta["title"] == TITLE
    m = re.search(r"<title>(.*?)</title>", _page(), re.IGNORECASE | re.DOTALL)
    assert m and m.group(1).strip() == TITLE


def test_w53_page_is_fully_local_and_original():
    page = _page()
    assert "connect-src 'none'" in page
    assert "<script src" not in page.lower()
    assert "fetch(" not in page
    assert "XMLHttpRequest" not in page
    assert 'id="detective-core"' in page
    assert "localStorage" in page
    assert "murdle" not in page.lower()


def test_w53_generated_cases_have_unique_solution(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available to run the in-page game core")
    m = re.search(r'<script id="detective-core">(.*?)</script>', _page(), re.DOTALL)
    assert m, "detective-core script missing"
    harness = (
        m.group(1)
        + """
function verifyCase(gc) {
  var info = DetectiveCore.DIFFICULTY_INFO[gc.difficulty];
  if (gc.size !== info.size) return "size mismatch";
  if (gc.clues.length < Math.min(info.minClues, 3)) return "too few clues";
  if (DetectiveCore.countDistinctTriples(gc.clues, gc.size, 2) !== 1) return "not unique";
  var sol = gc.solution;
  if (sol.weaponBySuspect[sol.culprit] !== sol.weapon) return "weapon mismatch";
  if (sol.locationBySuspect[sol.culprit] !== sol.location) return "location mismatch";
  var inv = new Array(gc.size).fill(0);
  sol.weaponBySuspect.forEach(function (v, s) { inv[v] = s; });
  for (var i = 0; i < gc.clues.length; i += 1) {
    var cl = gc.clues[i];
    if (!DetectiveCore.clueHolds(cl, sol.culprit, sol.weaponBySuspect, sol.locationBySuspect, inv)) {
      return "false clue " + JSON.stringify(cl);
    }
    ["ar", "en"].forEach(function (lang) {
      var txt = DetectiveCore.phrase(cl, gc, lang);
      if (!txt || txt.indexOf("{") >= 0) throw new Error("bad phrase " + lang + ": " + txt);
    });
  }
  var marks = DetectiveCore.emptyMarks(gc.size);
  var round = DetectiveCore.checkMarks(gc, marks);
  if (round.total !== 0) return "empty grid must tally zero";
  var hint = DetectiveCore.nextHint(gc, marks);
  if (!hint) return "hint missing on empty grid";
  marks[hint.grid][hint.row][hint.col] = 1;
  round = DetectiveCore.checkMarks(gc, marks);
  if (round.correct !== 1 || round.wrong !== 0) return "hint mark must be correct";
  return null;
}
var plan = [["easy", 15], ["medium", 10], ["hard", 3]];
var failures = [];
plan.forEach(function (cfg) {
  for (var i = 0; i < cfg[1]; i += 1) {
    var err = verifyCase(DetectiveCore.generateCase(cfg[0]));
    if (err) failures.push(cfg[0] + ": " + err);
  }
});
var arKeys = Object.keys(DetectiveCore.STRINGS.ar).sort();
var enKeys = Object.keys(DetectiveCore.STRINGS.en).sort();
if (JSON.stringify(arKeys) !== JSON.stringify(enKeys)) failures.push("string key parity");
["suspects", "weapons", "locations", "victims", "titles"].forEach(function (k) {
  if (DetectiveCore.POOLS.ar[k].length !== DetectiveCore.POOLS.en[k].length) {
    failures.push("pool parity " + k);
  }
});
if (DetectiveCore.scoreFor("easy", 0, 0, 0) !== 100) failures.push("score base");
if (DetectiveCore.scoreFor("easy", 600, 2, 1) >= 100) failures.push("score penalties");
["ar","en"].forEach(function (L) {
  var S = DetectiveCore.STRINGS[L];
  if (!S.guide_title) failures.push("guide title missing " + L);
  if (!Array.isArray(S.guide_sections) || S.guide_sections.length < 6) failures.push("guide sections " + L);
  else S.guide_sections.forEach(function (sec) { if (!sec[0] || !Array.isArray(sec[1]) || !sec[1].length) failures.push("guide shape " + L); });
});
var arGuide = JSON.stringify(DetectiveCore.STRINGS.ar.guide_sections || []);
var enGuide = JSON.stringify(DetectiveCore.STRINGS.en.guide_sections || []);
if ((DetectiveCore.STRINGS.ar.guide_sections || []).length !== (DetectiveCore.STRINGS.en.guide_sections || []).length) failures.push("guide parity");
if (arGuide.indexOf("الحبل") < 0 || arGuide.indexOf("المكتبة") < 0) failures.push("ar guide example");
if (enGuide.indexOf("rope") < 0 || enGuide.indexOf("library") < 0) failures.push("en guide example");
if (failures.length) { console.error("FAIL " + failures.join("; ")); process.exit(1); }
console.log("unique-solution cases verified across easy/medium/hard in ar+en");
"""
    )
    script = tmp_path / "w53_harness.js"
    script.write_text(harness, encoding="utf-8")
    result = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=180)
    assert result.returncode == 0, result.stdout + result.stderr


def test_w53_guide_present_in_both_languages():
    page = _page()
    # One guide only: a single guide block on the setup page, in both languages'
    # strings. The game page must not repeat it.
    assert page.count('class="guide-title"') == 1
    assert page.count('class="guide-body"') == 1
    assert page.count('<details class="guide"') == 1
    assert '<details class="guide" open>' in page
    assert page.count("guide_title:") == 2
    assert page.count("guide_sections:") == 2
    assert "دليل اللعب" in page
    assert "How to play" in page


def test_w53_two_pages_setup_then_game():
    page = _page()
    assert 'id="setup-page"' in page
    assert 'id="game-page"' in page
    assert 'data-page="setup"' in page
    assert 'data-page="game"' in page
    assert 'id="game-card"' not in page
    # The single guide lives on the setup page, before the game page.
    assert page.index('id="setup-page"') < page.index('<details class="guide"') < page.index('id="game-page"')
    # Game essentials live on the game page.
    game_start = page.index('id="game-page"')
    game_end = page.index('id="result"')
    for needle in ('id="clues"', 'id="grid-weapons"', 'id="grid-locations"', 'id="accuse-btn"', 'id="abandon-btn"'):
        assert game_start < page.index(needle) < game_end, needle
    # Navigation: starting a case switches to the game page and scrolls to top;
    # abandoning / finishing returns to setup or the result page.
    assert 'showPage("game"' in page
    assert 'showPage("setup"' in page
    assert 'showPage("result"' in page
    assert "window.scrollTo(0, 0)" in page
    assert '$("start-btn").addEventListener("click", startCase)' in page
