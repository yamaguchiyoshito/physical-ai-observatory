"""Presentation metadata for a versioned, offline reader.

The mapping is an editorial layout decision, not a new knowledge claim.
Only placements for visible exact product/figure revisions are exported.
"""
from __future__ import annotations

from .store import ROOT, ContractError, read_json

PLACEMENTS = ROOT / "design/presentation/figure-placements.json"


def _ref(value):
    if not isinstance(value, dict) or set(value) != {"id", "revision"}:
        raise ContractError("invalid reader placement reference")
    if not isinstance(value["id"], str) or not isinstance(value["revision"], int) or isinstance(value["revision"], bool) or value["revision"] < 1:
        raise ContractError("invalid reader placement identity")
    return value["id"], value["revision"]


def _rid(key):
    return f"{key[0]}.v{key[1]}"


def figure_placements(records, document=None, *, strict=False):
    document = read_json(PLACEMENTS) if document is None else document
    if document.get("version") != "1.0.0" or not isinstance(document.get("placements"), list):
        raise ContractError("invalid reader placement document")
    seen = set()
    result = {}
    for row in document["placements"]:
        if not isinstance(row, dict) or set(row) != {"product", "figure", "section", "heading"}:
            raise ContractError("invalid reader placement")
        product, figure = _ref(row["product"]), _ref(row["figure"])
        section = row["section"]
        if not isinstance(section, int) or isinstance(section, bool) or section < 0 or not isinstance(row["heading"], str):
            raise ContractError("invalid reader section")
        if (product, figure) in seen:
            raise ContractError("duplicate reader figure placement")
        seen.add((product, figure))
        if product not in records:
            if strict:
                raise ContractError("reader placement product missing")
            # An approved subset, demo, or alternate store must not expose it.
            continue
        p = records[product]
        if p["type"] != "product" or figure not in {_ref(x) for x in p["figure_refs"]}:
            raise ContractError("reader placement must refer to a product figure")
        if figure not in records or records[figure]["type"] != "figure":
            raise ContractError("reader placement figure missing")
        if section >= len(p["sections"]) or p["sections"][section]["heading"] != row["heading"]:
            raise ContractError("reader placement section changed")
        result.setdefault(_rid(product), {})[_rid(figure)] = section
    return result
