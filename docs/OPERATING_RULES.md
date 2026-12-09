# Operating Rules — تشغيل المستودع

> مثبتة بعد مراجعة المستودع + دورة RSS الأولى (2026-09).
> الهدف: منع تحويل الضوضاء إلى Opportunities.

## 1. هويتان، مساران

| | المسار A | المسار B |
|--|----------|----------|
| الاسم | Weekly micro-product factory | AI Market Opportunity Factory (V2) |
| المدخل | GitHub Issues | Signals (`data/signals/`) |
| القرار | triage + تصويت 👍 | Experiment → Decision (بشري) |
| الإنتاج | `weekly-build` → `products/weekly/` | Production Bridge → `products/bridge/` عند `execute` + `digital_micro` فقط |

لا تمرّر Issue مقبولاً تلقائياً على أنه «طلب سوق مثبت» لمسار B.

## 2. قاعدة Discovery (إلزامية)

**ممنوع** تشغيل:

```bash
python scripts/generate_opportunities.py
```

على:

- كل محتويات `data/signals/` دفعة واحدة بعد جمع RSS
- إشارات مصنّفة Supply / Promotion / Noise / Discussion العام

**مسموح** فقط بعد مراجعة يدوية، وعلى معرفات مختارة صراحةً، عندما تكون الإشارة:

- **Problem** (مفضّل) أو **Question** ضيق
- **Problem clarity** ≥ Medium
- يمكن صياغة فرضية بدون اختراع استعداد للدفع

دفعة الإشارات المجمعة في 2026-09-21 (~20 من ask/freelance) **مغلقة** لتوليد Opportunities ما لم تُراجع واحدةً واحدة ويُختار منها يدوياً.

## 3. مصادر RSS

- الجامع يقرأ **`config/signal_sources.json` → `feeds` فقط**.
- `disabled_feeds` = مجمّد (لا يُجمع تلقائياً): freelance firehose، newest، frontpage، وغيرها حسب الملاحظات في الملف.
- فشل HTTP لمصدر واحد لا يبرر اختراع بيانات.

```bash
# استكشاف حذر
python scripts/collect_web_signals.py --source hnrss_ask --limit 10 --dry-run
# جمع حقيقي بعد قرار واعٍ
python scripts/collect_web_signals.py --source hnrss_ask --limit 10
```

## 4. مسار B — لا أتمتة قرار

- Learning لا يغيّر status/score/verdict.
- Discovery Hint → Signal فقط بعد **accept بشري**.
- Analytics لا تخترع revenue أو demand.

## 5. قبل أي كود جديد

فضّل بالترتيب:

1. الالتزام بهذه القواعد
2. إشارات يدوية عالية الجودة لدورة واحدة
3. ثم hardening (تجربة running واحدة، ذرّية التخزين) عند الحاجة

لا Phase 10 / LLM discovery قبل حل عنق جودة الإشارة.


## 6. Signal Quality (Phase 2)

See [`docs/SIGNAL_QUALITY.md`](SIGNAL_QUALITY.md).

- Every ingested Signal is enriched with `intent_type`, `evidence_strength`, `qualification_status`.
- **Only `qualification_status=qualified`** may generate Opportunities (enforced in opportunity pipeline).
- `review` / `rejected` remain auditable; they are not market validation failures, they are quality filters.
- Manual override of quality fields is allowed on ingest when provided explicitly and valid.


## 7. Decision Gate (Phase 5)

See [`docs/DECISION_GATE.md`](DECISION_GATE.md).

- Signal quality ≠ Opportunity evidence ≠ Experiment results ≠ **Decision**
- Decision requires a **completed** Experiment, predefined criteria snapshot, and human rationale
- `execute` / `iterate` / `kill` are recorded outcomes — not automatic market truth
- Execute does **not** deploy a product; Iterate does **not** auto-start the next experiment


## 8. Production Bridge (Phase 6)

See [`docs/PRODUCTION_BRIDGE.md`](PRODUCTION_BRIDGE.md).

- Decision ≠ Production Specification ≠ Deployment ≠ Distribution
- Only **`execute`** creates a Production Spec; **`iterate`/`kill`** do not
- Spec status `ready` means authorized to plan/build later — not that a product was deployed


## 9. Distribution (Phase 7)

See [`docs/DISTRIBUTION.md`](DISTRIBUTION.md).

- Production Specification ≠ Distribution ≠ Publication
- Only from a **ready** Production Spec linked to **execute**
- Creating a plan does **not** mean the product was published externally
- No network publishing in this phase


## 10. Analytics & Learning (Phase 8)

See [`docs/ANALYTICS_LEARNING.md`](ANALYTICS_LEARNING.md).

- Analytics/Learning are **observational** only
- They must **not** change lifecycle status or create Opportunities/Decisions
- Closed-loop discovery feedback is **Phase 9**


## 11. Closed Loop (Phase 9)

See [`docs/CLOSED_LOOP.md`](CLOSED_LOOP.md).

- Learning → Discovery Feedback is a **hint**, not a Signal
- Human approval required; then **explicit** convert-to-signal
- New Signals still pass Phase 2 quality; no auto Opportunity


## 12. E2E Pilot (Phase 10)

See [`docs/PHASE_10_REPORT.md`](PHASE_10_REPORT.md).

- Pilot fixtures are **system validation**, not market validation
- Synthetic metrics must be labeled; do not treat them as real demand


## 13. Hardening (Phase 11)

See [`docs/PHASE_11_REPORT.md`](PHASE_11_REPORT.md).

- Prefer rejecting invalid transitions over silent repair
- Human gates must remain explicit (Decision, Feedback approve/convert, Distribution publication)
- Negative-path tests protect gates; do not weaken them for convenience


## 14. Control Plane (P0 — design lock only)

See:

- [`docs/AUTONOMOUS_POLICY_V0.md`](AUTONOMOUS_POLICY_V0.md) — Policy = authorization
- [`docs/ORCHESTRATOR_CONTRACT_V0.md`](ORCHESTRATOR_CONTRACT_V0.md) — Orchestrator = what/when

**Layering (authority order):**

1. System Kill Switch (`ORCHESTRATOR_ENABLED`)
2. Hard Guardrails
3. Policy evaluation
4. Orchestrator sequencing
5. LLM / agents (suggestion only — never authorization)

**P0 does not:**

- implement Orchestrator or Scheduler
- enable autonomous mode in production
- remove human gates from legacy mode
- publish or run live autonomous cycles

Autonomy begins only in a later phase after explicit activation + whitelist/guardrail config.


## 15. Orchestrator P1 (dry-run control plane)

See [`docs/P1_ORCHESTRATOR.md`](P1_ORCHESTRATOR.md).

- Default: `orchestrator_enabled=false` and CLI `--dry-run`
- Policy authorizes; Guardrails block side effects; Orchestrator only sequences
- Do not set `ORCHESTRATOR_ENABLED=true` until whitelist and budgets are reviewed


## 16. Dashboard P2

See [`docs/P2_DASHBOARD.md`](P2_DASHBOARD.md) and [`dashboard/`](../dashboard/).

- Rebuild: `python scripts/build_dashboard_data.py`
- UI reads `dashboard/data.json` only (real snapshot, not live DB)


## 17. Backend API P3

See [`docs/P3_BACKEND_API.md`](P3_BACKEND_API.md).

- Local-only (`127.0.0.1`); no live cycle via API
- Read endpoints over Factory stores; `POST /cycles/dry-run` only for orchestration


## 18. Knowledge & Similarity P4

See [`docs/P4_KNOWLEDGE_SIMILARITY.md`](P4_KNOWLEDGE_SIMILARITY.md).

- Similarity is **advisory only** — never approve/reject ideas automatically
- Read-only over Factory history; no store mutation


## 19. Experiment Runner P5

See [`docs/P5_EXPERIMENT_RUNNER.md`](P5_EXPERIMENT_RUNNER.md).

- Limited local artifacts + explicit metrics only
- Policy evaluation after complete is **advisory**
- No public publish and no Path A build from the runner


## 20. Automated Build P6

See [`docs/P6_AUTOMATED_BUILD.md`](P6_AUTOMATED_BUILD.md).

- Only after Decision `execute` and opportunity `building`
- Local `products/bridge/` only — not Path A weekly publish


## 21. Analytics & Learning P7

See [`docs/P7_ANALYTICS_LEARNING.md`](P7_ANALYTICS_LEARNING.md).

- Metrics are user/system supplied only — never fabricated
- Learning is advisory; does not reject similar ideas


## 22. Closed Autonomous Loop P8

See [`docs/P8_CLOSED_AUTONOMOUS_LOOP.md`](P8_CLOSED_AUTONOMOUS_LOOP.md).

- Hierarchy: Kill Switch → Guardrails → Policy → Orchestrator → P0–P7 → LLM proposals
- No public publish; dry-run default for safety

## 22. Product uniqueness and SaaS direction

See [`docs/PRODUCT_UNIQUENESS.md`](PRODUCT_UNIQUENESS.md).

- Active `week_id` values are unique case-insensitively.
- New product titles must not duplicate an active product after normalization.
- Automatic template selection avoids the templates used by the two newest products.
- New products must state a concrete user problem, audience, value proposition, core workflow, conversion path, retention signal, and monetization hypothesis.
- Legacy repeated demo titles are warnings, not patterns for new products.
