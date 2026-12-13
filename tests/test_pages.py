from copy import deepcopy
from pathlib import Path

import pytest

from observatory.pages import build_pages, _payload
from observatory.store import CORE, ROOT, ContractError, read_store, record_path, write_json

DEMO = ROOT / "examples/demo/data"


def test_pages_build_respects_release_boundary(tmp_path):
    out = tmp_path / "pages"
    result = build_pages(out, png=False)
    from observatory.experience import select_records
    approved = select_records(read_store(CORE), False)
    assert result["approved_records"] == len(approved)
    assert _payload(out / "index.html")["records"] == [
        r for _, r in sorted(approved.items())]
    assert not _payload(out / "index.html")["preview"]
    assert "架空データ" not in (out / "index.html").read_text()
    assert {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} == {
        "index.html"}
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


def test_pages_unapproved_opt_in_is_labelled_and_keeps_status(tmp_path):
    out = tmp_path / "pages"
    core = read_store(CORE)
    result = build_pages(out, png=False, include_unapproved=True)
    data = _payload(out / "index.html")
    assert data["preview"] and data["mode"] == "core"
    assert data["records"] == [r for _, r in sorted(core.items())]
    assert result["root_records"] == len(core)
    assert all(r["classification"] == "public" for r in data["records"])
    html = (out / "index.html").read_text()
    assert "公開プレビュー・未承認を含む" in html and "非公開プレビュー" not in html


def test_pages_unapproved_rejects_non_public(tmp_path):
    records = deepcopy(read_store(DEMO))
    core = tmp_path / "core"
    for r in records.values():
        write_json(core / record_path(r), r)
    with pytest.raises(ContractError):
        build_pages(tmp_path / "out", core=core, png=False, include_unapproved=True)


def test_pages_hides_internal_views_without_dropping_records(tmp_path):
    out = tmp_path / "pages"
    build_pages(out, png=False, include_unapproved=True)
    data = _payload(out / "index.html")
    shown = [v["id"] for g in data["presentation"]["navigation"] for v in g["views"]]
    assert shown == ["today", "timeline", "reports", "lexicon", "players"]
    assert [g["label"] for g in data["presentation"]["navigation"]] == ["観測", "読む", "探索"]
    assert data["record_count"] == len(read_store(CORE))


def test_public_reading_focus_build_identity(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    out = tmp_path / "focus"
    build_pages(out, png=False, include_unapproved=True)
    html = (out / "index.html").read_text()
    data = _payload(out / "index.html")
    assert data["presentation"]["build_revision"] == "a" * 40
    assert ".shell.reading-focus" in html
    assert "readerToolbar" in html and "readerLink" in html
    assert data["record_count"] == len(read_store(CORE))
    assert [v["id"] for g in data["presentation"]["navigation"] for v in g["views"]] == [
        "today", "timeline", "reports", "lexicon", "players"]
