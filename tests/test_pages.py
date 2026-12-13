from copy import deepcopy
from pathlib import Path

import pytest

from observatory.pages import build_pages, _payload, DEMO
from observatory.store import CORE, ContractError, read_store, record_path, write_json


def test_pages_build_respects_release_boundary(tmp_path):
    out = tmp_path / "pages"
    result = build_pages(out, png=False)
    from observatory.experience import select_records
    approved = select_records(read_store(CORE), False)
    assert result["approved_records"] == len(approved)
    assert _payload(out / "index.html")["records"] == [
        r for _, r in sorted(approved.items())]
    assert not _payload(out / "index.html")["preview"]
    data = _payload(out / "demo/index.html")
    assert data["mode"] == "demo" and data["preview"]
    assert all(r["classification"] == "demo" for r in data["records"])
    assert "架空データでUIを試す" in (out / "index.html").read_text()
    assert "架空データ・検証専用" in (out / "demo/index.html").read_text()
    assert {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} == {
        "index.html", "demo/index.html"}
    with pytest.raises(ContractError, match="new or empty"):
        build_pages(out, png=False)


def test_pages_excludes_unapproved_and_keeps_approved(tmp_path):
    records = deepcopy(read_store(DEMO))
    core = tmp_path / "core"
    for r in records.values():
        r["classification"] = "public"
    for r in records.values():
        write_json(core / record_path(r), r)
    first = tmp_path / "draft-only"
    assert build_pages(first, core=core, png=False)["approved_records"] == 0
    product = records[("prd-demo-brief", 1)]
    product.update(status="approved", review_ref="test-review-only")
    figure = records[("fig-demo-loop", 1)]
    figure["status"] = "reviewed"
    write_json(core / record_path(product), product)
    write_json(core / record_path(figure), figure)
    second = tmp_path / "approved"
    assert build_pages(second, core=core, png=False)["approved_products"] == 1
    released = _payload(second / "index.html")["records"]
    assert not any(r["type"] == "candidate" for r in released)
    assert any(r["type"] == "product" and r["status"] == "approved" for r in released)
