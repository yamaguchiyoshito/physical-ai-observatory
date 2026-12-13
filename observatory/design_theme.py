"""Resolve trusted design tokens into CSS, Figure palette and navigation."""
from __future__ import annotations

import re
from math import isfinite

from .store import ROOT, ContractError, read_json
from .figure_layout import ROLE_LABELS, RELATION_LABELS

THEME = "design/themes/quiet-intelligence.json"
COLOR = "design/tokens/primitives/color.json"
TYPE = "design/tokens/primitives/typography.json"
GEOMETRY = "design/tokens/primitives/geometry.json"
SEMANTIC = "design/tokens/semantic/colors.json"
VISUAL = "design/tokens/visualization/palettes.json"
PRESENTATION = "config/presentation-contracts.json"


def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", value):
        raise ContractError("invalid design token name")
    return value.replace("_", "-")


def _number(value, lo=0, hi=4096):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not lo <= value <= hi:
        raise ContractError("invalid numeric design token")
    return str(value)


def _fonts(values):
    if not isinstance(values, list) or not values:
        raise ContractError("invalid font family list")
    for value in values:
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9 -]+", value):
            raise ContractError("invalid font family token")
    return ", ".join('"' + v + '"' if " " in v else v for v in values)


def resolve_theme():
    theme = read_json(ROOT / THEME)
    if theme["id"] != "quiet-intelligence" or not {COLOR, TYPE, GEOMETRY, SEMANTIC, VISUAL, PRESENTATION} <= set(theme["token_files"]):
        raise ContractError("incomplete experience theme")
    colors = read_json(ROOT / COLOR)["colors"]
    typography = read_json(ROOT / TYPE)
    geometry = read_json(ROOT / GEOMETRY)
    semantic = read_json(ROOT / SEMANTIC)
    visual = read_json(ROOT / VISUAL)
    presentation = read_json(ROOT / PRESENTATION)
    if not all(isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) for v in colors.values()):
        raise ContractError("invalid primitive color")
    variables = {}

    def add(name, value):
        if name in variables:
            raise ContractError("duplicate resolved design token")
        variables[name] = value

    def color(key):
        if key not in colors:
            raise ContractError("unknown primitive color")
        return colors[key]

    for key, value in colors.items():
        add("color-" + _name(key), value)
    for key, ref in semantic["ui"].items():
        add("ui-" + _name(key), color(ref))
    for group in ("knowledge", "status"):
        for key, role in semantic[group].items():
            for part in ("color", "background", "text"):
                if part in role:
                    add(f"{group}-{_name(key)}-{part}", color(role[part]))
    for key, value in typography["font_families"].items():
        add("font-" + _name(key), _fonts(value))
    for key, role in typography["roles"].items():
        prefix = "type-" + _name(key)
        add(prefix + "-size", _number(role["size_px"], 12, 96) + "px")
        add(prefix + "-line", _number(role["line_height"], 1, 3))
        add(prefix + "-weight", _number(role["weight"], 100, 900))
    for key, value in geometry["spacing_px"].items():
        add("space-" + _name(key), _number(value) + "px")
    for key, value in geometry["radius_px"].items():
        add("radius-" + _name(key), _number(value) + "px")
    for key, value in geometry["layout"].items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            add("layout-" + _name(key.removesuffix("_px")), _number(value, 1) + "px")
    for key, value in zip(("inspector-min", "inspector-max"), geometry["layout"]["inspector_width_px"]):
        add("layout-" + key, _number(value, 1) + "px")
    for density, values in geometry["density"].items():
        for key, value in values.items():
            add("density-" + _name(density) + "-" + _name(key.removesuffix("_px")), _number(value) + "px")
    for i, item in enumerate(visual["categorical"], 1):
        add(f"series-{i}", color(item["color"]))
        add(f"series-{i}-tint", color(item["tint"]))

    groups = []
    covered = []
    for group in presentation["navigation_groups"]:
        group_id = _name(group["id"])
        views = []
        for view in group["views"]:
            entry = presentation["views"][view]
            if entry["group"] != group["id"] or view in covered:
                raise ContractError("invalid navigation grouping")
            _name(view)
            covered.append(view)
            views.append({"id": view, "label": entry["label"]})
        groups.append({"id": group_id, "label": group["label"], "views": views})
    if set(covered) != set(presentation["views"]):
        raise ContractError("incomplete navigation grouping")
    atlas = []
    seen_types = set()
    for group in visual["atlas_entity_groups"]:
        name = _name(group["id"])
        if seen_types.intersection(group["types"]):
            raise ContractError("duplicate Atlas entity type")
        seen_types.update(group["types"])
        add("atlas-" + name, color(group["color"]))
        add("atlas-" + name + "-tint", color(group["tint"]))
        atlas.append({"id": name, "label": group["label"], "types": group["types"]})

    ui = semantic["ui"]
    # Temporary aliases for existing explorer component styles. No legacy color
    # values are read by the new shell.
    for k, v in {"background": ui["background"], "surface": ui["surface"],
                 "ink": ui["text"], "muted": ui["text_secondary"],
                 "border": ui["border"], "primary": ui["primary"],
                 "secondary": "violet", "accent": ui["focus"]}.items():
        add(k, color(v))
    figure_style = {
        "ink": color(ui["text"]), "edge": color(ui["text_secondary"]),
        "surface": color(ui["surface"]), "track": color("pale_slate"),
        "bar": color(ui["primary"]), "font": _fonts(typography["font_families"]["figure"]),
        "border": color(ui["border"]),
        "geometry": {k: float(_number(v, 1)) for k, v in geometry["figure"].items()},
        "type": {k: {"size_px": float(_number(typography["roles"][k]["size_px"], 14, 96)),
                     "line_height": float(_number(typography["roles"][k]["line_height"], 1, 3)),
                     "weight": float(_number(typography["roles"][k]["weight"], 100, 900))}
                 for k in ("figure_label", "figure_content", "figure_value")},
        "roles": {k: color(v["color"]) for k, v in semantic["knowledge"].items()},
        "tints": {k: color(v["background"]) for k, v in semantic["knowledge"].items()},
    }
    return {
        "css": ":root{" + ";".join(f"--{k}:{v}" for k, v in sorted(variables.items())) + "}\n",
        "figure_style": figure_style,
        "presentation": {"theme": theme["id"], "version": theme["version"],
                         "navigation": groups, "atlas_groups": atlas,
                         "reader_defaults": presentation["reader_defaults"],
                         "reader": presentation["reader"],
                         "ui_components": presentation["ui_components"],
                         "figure_labels": {"roles": ROLE_LABELS, "relations": RELATION_LABELS}},
    }
