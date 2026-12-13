"""Regression checks for the relevance-first shell; DOM checks live in browser smoke."""
import json
import re

from observatory.experience import build_experience
from observatory.store import ROOT, read_store


def test_relevance_shell_keeps_payload_without_diagnostic_ui(tmp_path, monkeypatch):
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
    script = (ROOT / "design/experience/app.js").read_text(encoding="utf-8")
    for forbidden in ("site-diagnostics", "detail-audit", "reader-audit", "build_revision", "r.model", "manifest_id", "記録時刻：", "生成モデル：", "Manifest：", "根拠 '+r.refs.length", "参照レポート '+"):
        assert forbidden not in script
    assert "他の版・関連知識" in script
    assert "monthChart()" in html  # still used by the observation distribution view
