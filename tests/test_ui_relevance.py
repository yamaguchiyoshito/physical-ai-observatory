"""Regression checks for the relevance-first shell; DOM checks live in browser smoke."""
import json
import re

from observatory.experience import build_experience
from observatory.store import ROOT, read_store


def test_relevance_shell_keeps_payload_and_diagnostics(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    demo = ROOT / "examples/demo/data"
    out = tmp_path / "experience"
    build_experience(demo, "demo", out, preview=True)
    html = (out / "index.html").read_text(encoding="utf-8")
    payload = json.loads(re.search(r'<script id="knowledge" type="application/json">(.*?)</script>', html).group(1))
    assert payload["records"] == [r for _, r in sorted(read_store(demo).items())]
    assert payload["presentation"]["build_revision"] == "a" * 40
    assert 'class="rail-foot"' not in html
    assert '架空データ・検証専用' in html
    assert "function metrics()" not in html
    assert "site-diagnostics" in html and "detail-audit" in html
    assert "monthChart()" in html  # still used by the observation distribution view
