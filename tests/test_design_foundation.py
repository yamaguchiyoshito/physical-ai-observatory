"""Check the adopted design specification, not legacy UI conformance."""
from pathlib import Path
import re

from observatory.production import _config_paths, prepare
from observatory.store import ROOT, read_json

THEME = "design/themes/quiet-intelligence.json"


def load(path):
    return read_json(ROOT / path)


def luminance(value):
    rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
    return sum(x * w for x, w in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


def test_design_tokens_and_contrast():
    theme = load(THEME)
    assert theme["status"] == "approved-design-foundation"
    assert theme["runtime_status"] == "exploration-migrated"
    assert theme["runtime_coverage"]["exploration_layout"] == "active"
    assert theme["runtime_coverage"]["reader"] == "active"
    colors = load("design/tokens/primitives/color.json")["colors"]
    semantic = load("design/tokens/semantic/colors.json")
    vis = load("design/tokens/visualization/palettes.json")
    assert all(re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in colors.values())
    assert all(x in colors for x in theme["brand"].values())
    assert all(x in colors for x in semantic["ui"].values())
    for r in semantic["knowledge"].values():
        assert all(r[k] in colors for k in ("color", "background", "text"))
        assert contrast(colors[r["text"]], colors[r["background"]]) >= 4.5
    for r in semantic["status"].values():
        assert contrast(colors[r["color"]], colors[r["background"]]) >= 4.5
    for key, threshold in (("text_pairs", 4.5), ("control_pairs", 3.0)):
        for a, b in semantic["contrast"][key]:
            assert contrast(colors[a], colors[b]) >= threshold, (a, b)
    assert len(vis["categorical"]) == 8
    for item in vis["categorical"]:
        assert item["tint"] in colors
        assert contrast(colors[item["color"]], colors["white"]) >= 4.5
        assert contrast(colors[vis["text_on_tints"]], colors[item["tint"]]) >= 4.5
    for scale in vis["sequential"].values():
        values = [luminance(colors[k]) for k in scale]
        assert values == sorted(values, reverse=True)
    diverging = vis["diverging"]
    assert diverging["blue_ochre"][diverging["center_index"]] == "mist"
    assert all(k in colors for k in diverging["blue_ochre"])
    assert all(k in colors for k in vis["architecture"].values())
    assert all(k in colors for k in vis["warning_reserved"])


def test_presentation_respects_existing_contract():
    p = load("config/presentation-contracts.json")
    e = load("config/edition-contracts.json")
    assert len(p["views"]) == 10
    assert set(p["reader_defaults"]) == {"brief", "academy", "research", "executive", "business"}
    for profile, values in p["reader_defaults"].items():
        assert Path(ROOT / "profiles" / (profile + ".json")).is_file()
        assert 0 < values["target_chars"][0] <= values["target_chars"][1] <= e["profiles"][profile]["max_body_characters"]
    assert all(v["layout"] in p["layouts"] for v in p["views"].values())
    assert p["figure_placement"]["require_explicit_mapping"]
    typography = load("design/tokens/primitives/typography.json")
    geometry = load("design/tokens/primitives/geometry.json")
    assert typography["reading"]["max_width_px"] == geometry["layout"]["reader_max_width_px"]
    assert typography["reading"]["paragraph_gap_px"] == geometry["spacing_px"]["m"]
    assert typography["figure_min_rendered_label_px"] == geometry["figure"]["min_rendered_label_px"]


def test_foundation_in_all_production_manifests(tmp_path):
    theme = load(THEME)
    required = {THEME, *theme["token_files"]}
    registry = load("rules/registry.json")["rules"]
    ids = {"color", "visualization", "typography", "layout", "ux", "accessibility"}
    assert ids <= {r["id"] for r in registry}
    assert len({r["id"] for r in registry}) == len(registry)
    required |= {r["path"] for r in registry if r["id"] in ids}
    for period in ("daily", "weekly", "monthly", "backfill", "policy-change", "regenerate"):
        _, _, paths = _config_paths(period)
        assert required <= set(paths)
        assert all((ROOT / p).is_file() for p in paths)
    request = tmp_path / "request"
    m, _ = prepare(ROOT / "examples/demo/data", "demo", "daily", "2026-12-12", "2026-12-12", "2026-12-13", request)
    assert required <= {x["path"] for x in m["config_files"]}
    body = (request / "agent-request.md").read_text(encoding="utf-8")
    assert all(p in body for p in required)
    assert "Quiet Intelligence" in body
