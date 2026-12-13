"""Reader layout metadata is versioned and cannot widen release scope."""
from copy import deepcopy
import json
import re

import pytest

from observatory.experience import build_experience
from observatory.reader import figure_placements, PLACEMENTS
from observatory.store import ROOT, CORE, ContractError, read_json, read_store


def test_placements_match_canonical_versions():
    data = read_store(CORE)
    mapping = figure_placements(data, strict=True)
    assert len(mapping) == 4
    assert sum(map(len, mapping.values())) == 6
    assert mapping["prd-special-20261213-experience-research.v1"]["fig-202611-groot2-adaptation.v1"] == 2


def test_placement_errors_and_subset():
    data = read_store(CORE)
    doc = read_json(PLACEMENTS)
    assert figure_placements({}, doc) == {}
    with pytest.raises(ContractError, match="product missing"):
        figure_placements({}, doc, strict=True)
    bad = deepcopy(doc)
    bad["placements"][0]["heading"] = "wrong"
    with pytest.raises(ContractError, match="section changed"):
        figure_placements(data, bad)
    bad = deepcopy(doc)
    bad["placements"].append(bad["placements"][0])
    with pytest.raises(ContractError, match="duplicate"):
        figure_placements(data, bad)
    bad = deepcopy(doc)
    bad["placements"][0]["figure"]["revision"] = 999
    with pytest.raises(ContractError, match="product figure"):
        figure_placements(data, bad)


def test_reader_metadata_respects_visibility(tmp_path):
    demo = ROOT / "examples/demo/data"
    out = tmp_path / "preview"
    build_experience(demo, "demo", out, preview=True)
    data = json.loads(re.search(r'<script id="knowledge" type="application/json">(.*?)</script>',
                               (out / "index.html").read_text(), re.S)[1])
    assert data["presentation"]["figure_placements"] == {}
    assert data["presentation"]["reader"]["layout"] == "independent-reader"
    assert data["presentation"]["reader_defaults"]["research"]["time_minutes_min"] == 15
