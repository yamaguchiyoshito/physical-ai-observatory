"""Build the Pages distribution, never the private knowledge preview.

The root is the existing approved-only release closure. The separate /demo/
contains only the explicitly synthetic demo store. Neither the repository nor
private preview artifacts are copied into the Pages artifact.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .experience import build_experience, select_records
from .store import CORE, ROOT, ContractError, key, read_store, validate_store

DEMO = ROOT / "examples/demo/data"
KNOWLEDGE = re.compile(r'<script id="knowledge" type="application/json">(.*?)</script>', re.S)
NAV = '<nav id="nav" aria-label="ビュー" data-open="false"></nav>'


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


def _link(path, link):
    html = path.read_text(encoding="utf-8")
    if html.count(NAV) != 1:
        raise ContractError("Pages navigation anchor changed")
    path.write_text(html.replace(NAV, link + "\n" + NAV), encoding="utf-8")


def build_pages(out: Path, *, core=CORE, demo=DEMO, png=True):
    # Only accept a fresh output directory. Never stage the repo itself.
    out = Path(out)
    if (out.is_symlink() or out.resolve() == ROOT.resolve()
            or any(out.resolve().is_relative_to(p.resolve()) for p in (core, demo))
            or (out.exists() and (not out.is_dir() or any(out.iterdir())))):
        raise ContractError("Pages output must be new or empty and outside stores")
    records = read_store(core)
    validate_store(records, "core")
    demo_records = read_store(demo)
    validate_store(demo_records, "demo")
    if any(r["classification"] != "demo" for r in demo_records.values()):
        raise ContractError("public demo may contain only synthetic demo records")

    approved = select_records(records, False)
    build_experience(core, "core", out, png=png)
    build_experience(demo, "demo", out / "demo", preview=True, png=png)
    _link(out / "index.html",
          '<a class="source-link" href="./demo/">架空データでUIを試す</a>')
    _link(out / "demo/index.html",
          '<a class="source-link" href="../">承認済み知識の公開版へ</a>')
    _verify(out / "index.html", approved, "core", False)
    _verify(out / "demo/index.html", demo_records, "demo", True)

    # Permit exactly the two generated HTML files and their own generated PNGs.
    expected_files = {"index.html", "demo/index.html"}
    if png:
        for prefix, selected in (("", approved), ("demo/", demo_records)):
            expected_files.update(
                prefix + f"figures/{r['id']}.v{r['revision']}.png"
                for r in selected.values() if r["type"] == "figure")
    actual_files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    if any(p.is_symlink() for p in out.rglob("*")) or actual_files != expected_files:
        raise ContractError("unexpected files in Pages artifact")
    return {"approved_records": len(approved),
            "approved_products": sum(r["type"] == "product" for r in approved.values()),
            "demo_records": len(demo_records), "files": len(actual_files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--no-png", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build_pages(args.out, png=not args.no_png), ensure_ascii=False))


if __name__ == "__main__":
    main()
