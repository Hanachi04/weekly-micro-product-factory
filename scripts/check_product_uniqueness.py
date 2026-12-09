#!/usr/bin/env python3
"""Check the weekly-product catalog for duplicates and missing paths.

This script is deliberately conservative:

- Case-insensitive week-id collisions are hard errors (for example,
  ``2026-W48`` and ``2026-w48`` cannot both be active products).
- Catalog entries whose product directory is missing are hard errors.
- Repeated normalized titles are reported as warnings for legacy history,
  but become errors when checking a new candidate or when
  ``--fail-title-duplicates`` is set.
- A candidate is rejected when its normalized title is already used by an
  active product, or when its template matches one of the two most recent
  active products (the same rule enforced by the weekly workflow).

The script only reads ``catalog/index.json`` and ``products/weekly/*/meta.json``;
it never changes the repository.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "catalog" / "index.json"
WEEKLY_DIR = ROOT / "products" / "weekly"


def normalize_title(text: str | None) -> str:
    """Normalize a product title for duplicate detection."""
    if not text:
        return ""
    # Convert Arabic letter variants to a canonical form.
    normalized = str(text)
    for src, dst in {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ة": "ه",
        "ؤ": "و",
        "ئ": "ي",
    }.items():
        normalized = normalized.replace(src, dst)
    # Remove Arabic diacritics and tatweel (kashida).
    normalized = "".join(
        ch for ch in normalized if unicodedata.category(ch) not in {"Mn", "Me"}
    )
    normalized = normalized.replace("ـ", " ").lower()
    normalized = re.sub(r"[^0-9A-Za-z\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def load_catalog(catalog_path: Path = CATALOG_PATH) -> dict:
    return json.loads(catalog_path.read_text(encoding="utf-8"))


def load_meta_files(weekly_dir: Path = WEEKLY_DIR) -> list[tuple[str, dict]]:
    metas: list[tuple[str, dict]] = []
    if not weekly_dir.exists():
        return metas
    for meta_path in sorted(weekly_dir.glob("*/meta.json")):
        try:
            metas.append(
                (meta_path.parent.name, json.loads(meta_path.read_text(encoding="utf-8")))
            )
        except (OSError, json.JSONDecodeError):
            continue
    return metas


def find_week_id_collisions(catalog: dict, root: Path = ROOT) -> list[str]:
    """Return normalized week ids used by more than one active product."""
    seen: dict[str, list[str]] = defaultdict(list)
    products = catalog.get("products") or []
    for product in products:
        week = str(product.get("week") or "").strip()
        path = str(product.get("path") or "").strip()
        dir_name = Path(path).name if path else week
        for candidate in {week, dir_name}:
            if candidate:
                seen[candidate.lower()].append(week or dir_name)

    weekly_dir = root / "products" / "weekly"
    if weekly_dir.exists():
        for child in sorted(weekly_dir.iterdir()):
            if child.is_dir():
                seen.setdefault(child.name.lower(), []).append(child.name)

    return sorted(key for key, values in seen.items() if len(set(values)) > 1)


def find_title_duplicates(catalog: dict) -> dict[str, list[str]]:
    """Group active product weeks by normalized title.

    Returns only groups with more than one product.
    """
    groups: dict[str, list[str]] = defaultdict(list)
    for product in catalog.get("products") or []:
        title = normalize_title(str(product.get("title") or ""))
        if title:
            groups[title].append(str(product.get("week") or product.get("path") or "?"))
    return {title: weeks for title, weeks in groups.items() if len(weeks) > 1}


def recent_templates(catalog: dict, limit: int = 2) -> list[str]:
    """Templates of the newest active products, by ``generated_at``."""
    products = list(catalog.get("products") or [])
    products.sort(key=lambda p: str(p.get("generated_at") or ""), reverse=True)
    templates: list[str] = []
    for product in products[:limit]:
        template = str(product.get("template") or "").strip()
        if template:
            templates.append(template)
    return templates


def candidate_errors(
    catalog: dict, candidate_title: str | None, candidate_template: str | None
) -> list[str]:
    errors: list[str] = []
    if not candidate_title:
        return errors

    normalized_candidate = normalize_title(candidate_title)
    for product in catalog.get("products") or []:
        if normalize_title(str(product.get("title") or "")) == normalized_candidate:
            errors.append(
                f"candidate title duplicates active product "
                f"{product.get('week')}: {candidate_title!r}"
            )
            break

    if candidate_template and candidate_template in recent_templates(catalog):
        errors.append(
            f"candidate template {candidate_template!r} repeats one of the "
            "two most recent active products"
        )
    return errors


def check_catalog(catalog: dict, root: Path = ROOT) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    products = catalog.get("products") or []
    for product in products:
        path = str(product.get("path") or "")
        if path and not (root / path).is_dir():
            errors.append(f"catalog path missing on disk: {path} ({product.get('week')})")

    for week_id in find_week_id_collisions(catalog, root):
        errors.append(f"case-insensitive week_id collision: {week_id}")

    title_duplicates = find_title_duplicates(catalog)
    for title, weeks in sorted(title_duplicates.items()):
        message = f"legacy repeated title {title!r} in weeks: {', '.join(weeks)}"
        warnings.append(message)

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check weekly product uniqueness")
    parser.add_argument("--catalog", type=Path, default=CATALOG_PATH)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    parser.add_argument("--candidate-title", default="")
    parser.add_argument("--candidate-template", default="")
    parser.add_argument("--fail-title-duplicates", action="store_true")
    args = parser.parse_args(argv)

    try:
        catalog = load_catalog(args.catalog)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read catalog {args.catalog}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = check_catalog(catalog, args.root)
    if args.fail_title_duplicates:
        errors.extend(
            f"repeated title {title!r} in weeks: {', '.join(weeks)}"
            for title, weeks in sorted(find_title_duplicates(catalog).items())
        )

    if args.candidate_title:
        errors.extend(
            candidate_errors(catalog, args.candidate_title, args.candidate_template or None)
        )

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if errors:
        return 1
    print("Product uniqueness check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
