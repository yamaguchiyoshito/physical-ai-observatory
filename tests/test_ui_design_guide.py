"""The UI guide references the authoritative rules and palette."""
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from observatory.production import _config_paths
from observatory.store import ROOT, read_json

RULE = "rules/ui-design.md"
GUIDE = ROOT / "docs/design-system/ui-design-guide.md"


def test_ui_rule_registry_and_manifest():
    registry = read_json(ROOT / "rules/registry.json")
    rule = [r for r in registry["rules"] if r["id"] == "ui-design"]
    assert len(rule) == 1 and rule[0]["path"] == RULE
    assert rule[0]["severity"] == "mandatory"
    assert rule[0]["version"] == "1.5.0"
    text = (ROOT / RULE).read_text(encoding="utf-8")
    assert re.findall(r"^- (UI-\d{2}) (?:MUST|SHOULD|MAY):", text, re.M) == [
        f"UI-{i:02d}" for i in range(1, 52)]
    for period in ("daily", "weekly", "monthly", "backfill", "policy-change", "regenerate"):
        assert RULE in _config_paths(period)[2]


def test_ui_guide_figures_use_shared_palette_and_safe_svg():
    body = GUIDE.read_text(encoding="utf-8")
    paths = re.findall(r"!\[[^\]]+\]\((figures/[^)]+\.svg)\)", body)
    assert len(paths) == len(set(paths)) == 16
    colors = {x.lower() for x in read_json(ROOT / "design/tokens/primitives/color.json")["colors"].values()}
    ns = "{http://www.w3.org/2000/svg}"
    for relative in paths:
        p = GUIDE.parent / relative
        source = p.read_text(encoding="utf-8")
        tree = ET.fromstring(source)
        assert tree.tag == ns + "svg"
        assert tree.attrib["role"] == "img"
        assert tree.find(ns + "title").text and tree.find(ns + "desc").text
        assert set(x.lower() for x in re.findall(r"#[0-9a-fA-F]{6}\b", source)) <= colors
        for element in tree.iter():
            assert element.tag in {ns + x for x in ("svg", "title", "desc", "rect", "line", "path", "text")}
            assert not any(k.lower().startswith("on") or "href" in k.lower() for k in element.attrib)
        assert not re.search(r"font-size=\"(?:[0-9]|1[0-3])\"", source)

def test_information_visibility_rule_is_explicit():
    rule = (ROOT / RULE).read_text(encoding="utf-8")
    guide = GUIDE.read_text(encoding="utf-8")
    for label in ("PRIMARY", "ON_DEMAND", "DIAGNOSTIC", "OMIT"):
        assert label in rule and label in guide
    assert "Relevance before visibility" in rule
    assert "UI-31〜34" in guide

    assert "閲覧UIには一切描画しない" in rule
    assert "図版目録の根拠件数・参照レポート件数は表示しない" in rule

    assert "UI-35〜42" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
