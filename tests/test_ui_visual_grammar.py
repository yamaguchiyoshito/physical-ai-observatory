"""Visual grammar is local, semantic and compatible with the existing release boundary."""
from observatory.design_theme import resolve_theme
from observatory.store import ROOT, read_json


def test_visual_grammar_contract():
    p = read_json(ROOT / "config/presentation-contracts.json")
    components = p["ui_components"]
    assert components["category_tag_limit"] == 3
    assert components["icon_only"] == ["close", "clear-search"]
    assert resolve_theme()["presentation"]["ui_components"] == components
    css = (ROOT / "design/experience/components.css").read_text(encoding="utf-8")
    for role in ("category-tag", "profile-label", "status-mark", "filter-chip"):
        assert f".{role}" in css
    import re
    assert not re.search(r"#[0-9a-fA-F]{6}\b", css)
    script = (ROOT / "design/experience/app.js").read_text(encoding="utf-8")
    assert "const glyphs=Object.freeze(" in script
    assert "aria-hidden" in script and "currentColor" in script
    assert "appliedChips" in script and "category_tag_limit" in script
