"""W52 ghost-job detector: catalog wiring, local-only page, and the
five-ad functional test from the approved proposal (A2176006).

The scoring core ships inside the page as <script id="ghost-core"> and is
pure (no DOM), so this test extracts it and runs it under Node when Node
is available. Success criterion from the proposal: the five-case outcomes
and their reasons are understandable and map to apply / ask / skip — never
a claim that the tool proves an ad is ghost.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT / "products" / "weekly" / "2026-W52"
PAGE = PRODUCT / "index.html"
TITLE = "كاشف الوظائف الشبحية"

CASES = [
    ("active", "تعلن شركة بيانات عن حاجة لمهندس ضمن فريق المدفوعات، والمدير المباشر هو مدير الفريق التقني. مسؤولياتك: بناء واجهات API ومراجعة قواعد البيانات. التقنيات: Node.js. الراتب: 90000 دولار سنويًا. خطوات التوظيف: مكالمة ثم مقابلة ثم عرض خلال أسبوعين.", {"age": "fresh", "salaryShown": "yes", "officialPage": "yes", "reposted": "no", "recruiterKnown": "yes"}, "apply"),
    ("old", "نبحث دائمًا عن مرشحين ممتازين للانضمام إلى فريقنا الرائع. هذه فرصة لا تتكرر لبناء قاعدة مرشحين لوظائف مستقبلية. لا تفوّت الفرصة وكن جزءًا من بيئة ديناميكية شغوفة. أرسل سيرتك فقط.", {"age": "ancient", "salaryShown": "no", "officialPage": "unknown", "reposted": "yes", "recruiterKnown": "no"}, "skip"),
    ("amb", "مطلوب مسوّق محتوى عن بُعد. يذكر الإعلان راتبًا شهريًا يُحدد بعد المقابلة، ومهام عامة في كتابة المنشورات وإدارة الحسابات ونشر المحتوى أسبوعيًا. المنشور قبل شهر تقريبًا. لا يوجد ذكر للفريق أو المدير المباشر أو خطوات التوظيف أو مواعيد المقابلات.", {"age": "month", "salaryShown": "unclear", "officialPage": "no", "reposted": "unknown", "recruiterKnown": "unknown"}, "ask"),
    ("repeat", "مطلوب محاسب ضمن فريق المالية، المدير المباشر مدير المالية. مسؤولياتك: إغلاق شهري وتقارير. الأدوات: Excel. الراتب: 1200 دولار شهريًا. خطوات التوظيف واضحة.", {"age": "ancient", "salaryShown": "yes", "officialPage": "unknown", "reposted": "yes", "recruiterKnown": "unknown"}, "ask"),
    ("strange", "مطلوب مندوب مبيعات. الراتب: 800 دولار شهريًا. مسؤولياتك: زيارات العملاء وتقارير يومية. يرجى إرفاق صورة البطاقة الوطنية ورقم جواز السفر ورقم الحساب البنكي مع السيرة الذاتية.", {"age": "fresh", "salaryShown": "yes", "officialPage": "yes", "reposted": "no", "recruiterKnown": "yes"}, "skip"),
]


def _page() -> str:
    return PAGE.read_text(encoding="utf-8")


def test_w52_catalog_meta_and_title_agree():
    catalog = json.loads((ROOT / "catalog" / "index.json").read_text(encoding="utf-8"))
    entries = [p for p in catalog["products"] if p.get("week") == "2026-W52"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["title"] == TITLE
    assert entry["path"] == "products/weekly/2026-W52"
    assert entry["template"] == "ghost-job-checker"
    assert catalog["total_count"] == len(catalog["products"])
    meta = json.loads((PRODUCT / "meta.json").read_text(encoding="utf-8"))
    assert meta["week"] == "2026-W52"
    assert meta["title"] == TITLE
    m = re.search(r"<title>(.*?)</title>", _page(), re.IGNORECASE | re.DOTALL)
    assert m and m.group(1).strip() == TITLE


def test_w52_page_is_fully_local_and_honest():
    page = _page()
    assert "connect-src 'none'" in page
    assert "<script src" not in page.lower()
    assert "fetch(" not in page
    assert "XMLHttpRequest" not in page
    assert 'id="ghost-core"' in page
    assert "لا تستطيع الجزم" in page


def test_w52_five_ad_outcomes(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available to run the in-page scoring core")
    m = re.search(r'<script id="ghost-core">(.*?)</script>', _page(), re.DOTALL)
    assert m, "ghost-core script missing"
    harness = (
        m.group(1)
        + "\nvar cases = " + json.dumps(CASES, ensure_ascii=False) + ";\n"
        + "var out = cases.map(function(c){ var r = analyzeGhost(c[1], c[2]);"
        + " return {name:c[0], expected:c[3], got:r.outcome, score:r.score,"
        + " reasons:r.signals.length}; });\n"
        + "console.log(JSON.stringify(out));\n"
        + "var bad = out.filter(function(x){return x.got!==x.expected || x.reasons===0;});\n"
        + "if (bad.length) { console.error('FAIL '+JSON.stringify(bad)); process.exit(1); }\n"
    )
    script = tmp_path / "w52_harness.js"
    script.write_text(harness, encoding="utf-8")
    result = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
