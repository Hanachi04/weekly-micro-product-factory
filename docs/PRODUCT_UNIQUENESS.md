# Product uniqueness and SaaS direction

This policy is the working rule for weekly product production. It prevents the
catalog from growing by copying the same idea twice and steers new products
toward small, real SaaS experiences instead of interchangeable static pages.

## Non-negotiable uniqueness rules

1. **One active product per week id.** Week ids are compared
   case-insensitively: `2026-W48` and `2026-w48` are the same id.
2. **No repeated active title.** A new candidate whose normalized title matches
   an active product is rejected. Normalization handles extra spaces,
   punctuation, and common Arabic letter variants.
3. **No template repeat in the two latest products.** Automatic template
   selection avoids the templates used by the two newest products. An explicit
   template choice that repeats one of them fails the diversity gate.
4. **No silent overwrite.** Publishing to an existing product directory still
   requires the explicit `overwrite=true` workflow input.

Run the catalog guard locally or in CI:

```bash
python scripts/check_product_uniqueness.py
```

Check a proposed title/template before publishing:

```bash
python scripts/check_product_uniqueness.py \
  --candidate-title "منتج جديد" \
  --candidate-template "landing-page"
```

Legacy products created before this policy may repeat generic demo titles.
They are kept for history, but they are not eligible patterns for new work, and
the guard still warns about them.

## SaaS product standard

A new product should be a small, usable SaaS-style experience, not only a
static page. The product page should make these items explicit:

- **User problem:** one concrete problem and one audience.
- **Value proposition:** what changes for the user after using it.
- **Core workflow:** the first action the user can complete without guidance.
- **Conversion path:** a clear CTA, waitlist, signup, or purchase path.
- **Retention signal:** what makes the user return (saved state, history,
  reminders, shareable output, or a repeatable task).
- **Monetization hypothesis:** free, paid tier, subscription, credits, or
  another measurable path—without pretending that demand has been validated.

Static HTML is still the default delivery format until the project adds a
backend. A SaaS page can therefore be a polished landing page, onboarding
flow, dashboard preview, pricing page, waitlist, or local-first tool, but it
must not be a generic copy of an earlier calculator or landing page.

## What happened to the old duplicates

- `2026-w51` was archived because it collided with the upcoming `2026-W51`.
- `2026-w48` was moved to `products/archive/2026-w48-legacy` because it
  collided with the active `2026-W48`. The archived product remains in Git
  history and in the archive directory; it is no longer in the active catalog.

- Quality sort on 2026-12-23 (owner-approved): the active catalog was
  reduced from 14 records to 3 — `2026-W51` (order-confirmation portal,
  lead product), `2026-w52-legacy` (weekly habit tracker), and `2026-W50`
  (the single retained calculator). The other 11 records were moved
  unchanged to `products/archive/quality-sort-2026-12-23/` and removed
  from the active catalog: four byte-identical calculator copies
  (`2026-W49`, `2026-W48`, `2026-w54`, `2026-w38`), four identical static
  landing-page copies (`2026-w53-legacy`, `2026-w46`, `2026-w45`,
  `2026-w39`), the explicit test product (`2026-w55`), and two pages whose
  promised features were not implemented (`2026-w56` task list and
  `2026-w38-i1` Eid card) until they are rebuilt or corrected.
