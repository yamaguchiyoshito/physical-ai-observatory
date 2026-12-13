"""Regression checks for the shared runtime tokens and explorer shell."""
import base64
import json
import re

from observatory.design_theme import resolve_theme
from observatory.experience import build_experience, csp_hash
from observatory.render import render_figure
from observatory.store import ROOT, read_store, read_json

DEMO = ROOT / "examples/demo/data"


def test_resolved_design_roles():
    resolved = resolve_theme()
    primitive = read_json(ROOT / "design/tokens/primitives/color.json")["colors"]
    css = resolved["css"]
    assert "--ui-primary:" + primitive["blue"] in css
    assert "--ui-surface:" + primitive["white"] in css
    assert "--ui-selected-background:" + primitive["pale_blue"] in css
    assert "--space-l:24px" in css
    assert "--layout-header-height-target:56px" in css
    assert "--type-reading-body-size:17px" in css
    groups = resolved["presentation"]["navigation"]
    assert [g["id"] for g in groups] == ["observe", "read", "explore", "act"]
    assert len({v["id"] for g in groups for v in g["views"]}) == 10
    atlas = resolved["presentation"]["atlas_groups"]
    assert len(atlas) == 5
    assert len({t for g in atlas for t in g["types"]}) == 11
    assert resolved["figure_style"]["roles"]["insight"] == primitive["violet"]
    assert resolved["figure_style"]["roles"]["hypothesis"] == primitive["violet_dark"]


def test_shell_preview_uses_same_palette_and_csp(tmp_path):
    out = tmp_path / "preview"
    result = build_experience(DEMO, "demo", out, preview=True)
    assert result["records"] == 7
    html = (out / "index.html").read_text()
    assert 'id="nav-toggle"' in html and 'aria-expanded="false"' in html
    assert 'aria-label="検索をクリア"' in html
    style = re.search(r"<style>(.*?)</style>", html, re.S)[1]
    script = re.search(r'<script>(.*?)</script>', html, re.S)[1]
    assert csp_hash(style) in html and csp_hash(script) in html
    assert "#193f3b" not in style.lower()
    data = json.loads(re.search(r'<script id="knowledge" type="application/json">(.*?)</script>', html, re.S)[1])
    assert data["presentation"]["theme"] == "quiet-intelligence"
    figure = data["figures"]["fig-demo-loop.v1"]["svg"]
    svg = base64.b64decode(figure.split(",", 1)[1]).decode()
    record = read_store(DEMO)[("fig-demo-loop", 1)]
    assert svg == render_figure(record, style=resolve_theme()["figure_style"])
    assert render_figure(record) != svg
    assert data["records"] == [r for _, r in sorted(read_store(DEMO).items())]


def test_shared_shell_avoids_ad_hoc_colors():
    css = (ROOT / "design/experience/app.css").read_text()
    js = (ROOT / "design/experience/app.js").read_text()
    assert not re.search(r"#[0-9a-fA-F]{6}\b", css)
    assert not re.search(r"#[0-9a-fA-F]{6}\b", js)
    assert "prd-special-" not in js
