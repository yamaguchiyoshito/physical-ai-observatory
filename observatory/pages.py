"""Build the Pages distribution.

The root is the approved-only release closure by default. With the explicit
include_unapproved opt-in it is the full public-classified Core, labelled as
containing unapproved records; no review state is changed. The synthetic demo store
is not distributed.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .experience import build_experience, select_records
from .store import CORE, ROOT, ContractError, key, read_store, validate_store

KNOWLEDGE = re.compile(r'<script id="knowledge" type="application/json">(.*?)</script>', re.S)
UNAPPROVED_NOTICE = "公開プレビュー・未承認を含む"
# Views not offered to public readers (owner decision 2026-12-13).
PUBLIC_HIDDEN_VIEWS = ("atlas", "radar", "figures", "business", "evidence")


def _payload(path):
    matches = KNOWLEDGE.findall(path.read_text(encoding="utf-8"))
    if len(matches) != 1:
        raise ContractError("Pages must contain exactly one knowledge payload")
    return json.loads(matches[0])


def _verify(path, expected, mode, preview):
    data = _payload(path)
    if data["mode"] != mode or data["preview"] is not preview:
        raise ContractError("wrong Pages mode")
    actual = {key(r): r for r in data["records"]}
    if actual != expected or len(actual) != len(data["records"]):
        raise ContractError("Pages payload differs from permitted knowledge")
    if data["record_count"] != len(expected):
        raise ContractError("Pages count differs from permitted knowledge")
    allowed_figs = {f"{r['id']}.v{r['revision']}" for r in expected.values()
                    if r["type"] == "figure"}
    if set(data["figures"]) != allowed_figs:
        raise ContractError("unexpected Pages figures")
    if not set(data["presentation"]["figure_placements"]) <= {
        f"{r['id']}.v{r['revision']}" for r in expected.values()
        if r["type"] == "product"
    }:
        raise ContractError("unexpected Pages placement metadata")


def build_pages(out: Path, *, core=CORE, png=True, include_unapproved=False):
    # Only accept a fresh output directory. Never stage the repo itself.
    out = Path(out)
    if (out.is_symlink() or out.resolve() == ROOT.resolve()
            or any(out.resolve().is_relative_to(p.resolve()) for p in (core,))
            or (out.exists() and (not out.is_dir() or any(out.iterdir())))):
        raise ContractError("Pages output must be new or empty and outside stores")
    records = read_store(core)
    validate_store(records, "core")

    approved = select_records(records, include_unapproved)
    if include_unapproved:
        # Status stays as recorded; only public-classified Core may be shown.
        if any(r["classification"] != "public" for r in approved.values()):
            raise ContractError("unapproved Pages build may contain only public records")
        build_experience(core, "core", out, preview=True, png=png, notice=UNAPPROVED_NOTICE,
                         hidden_views=PUBLIC_HIDDEN_VIEWS)
    else:
        build_experience(core, "core", out, png=png, hidden_views=PUBLIC_HIDDEN_VIEWS)
    _verify(out / "index.html", approved, "core", include_unapproved)

    # Permit exactly the generated HTML file and its own generated PNGs.
    expected_files = {"index.html"}
    if png:
        expected_files.update(f"figures/{r['id']}.v{r['revision']}.png"
                              for r in approved.values() if r["type"] == "figure")
    actual_files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    if any(p.is_symlink() for p in out.rglob("*")) or actual_files != expected_files:
        raise ContractError("unexpected files in Pages artifact")
    released = select_records(records, False)
    return {"include_unapproved": include_unapproved, "root_records": len(approved),
            "approved_records": len(released),
            "approved_products": sum(r["type"] == "product" for r in released.values()),
            "files": len(actual_files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--no-png", action="store_true")
    parser.add_argument("--include-unapproved", action="store_true",
                        help="show the full public Core, labelled as unapproved")
    args = parser.parse_args()
    print(json.dumps(build_pages(args.out, png=not args.no_png,
                                 include_unapproved=args.include_unapproved), ensure_ascii=False))


if __name__ == "__main__":
    main()
