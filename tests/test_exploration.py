"""Exploration assets retain the same knowledge and publication contract."""
import json
import re

from observatory.experience import build_experience, csp_hash
from observatory.store import ROOT, read_json, read_store

DEMO = ROOT / "examples/demo/data"


def test_exploration_assets_and_csp(tmp_path):
    out = tmp_path / "site"
    result = build_experience(DEMO, "demo", out, preview=True)
    assert result["records"] == len(read_store(DEMO))
    html = (out / "index.html").read_text()
    css = re.search(r"<style>(.*?)</style>", html, re.S)[1]
    script = re.search(r"<script>(.*?)</script>", html, re.S)[1]
    assert csp_hash(css) in html and csp_hash(script) in html
    for selector in (".timeline-stream", ".dictionary-entry", ".player-directory",
                     ".atlas-map", ".figure-catalog"):
        assert selector in css
    payload = json.loads(re.search(r'<script id="knowledge" type="application/json">(.*?)</script>', html, re.S)[1])
    assert payload["records"] == [r for _, r in sorted(read_store(DEMO).items())]
    assert not re.search(r"#[0-9A-Fa-f]{6}\b", (ROOT / "design/experience/exploration.css").read_text())


def test_exploration_contract():
    config = read_json(ROOT / "config/presentation-contracts.json")["exploration"]
    assert config["timeline"]["date_bases"] == ["event", "published", "observed"]
    assert config["atlas"]["map_max_per_direction"] == 4
    assert config["atlas"]["relationship_scope"] == "latest-visible-relations-with-exact-endpoints"
    assert config["players"]["related_counts"] == "exact-visible-revision"
