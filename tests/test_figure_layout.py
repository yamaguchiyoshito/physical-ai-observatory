"""Geometry and semantic preservation of the Experience Figure renderer."""
import re
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

from observatory.design_theme import resolve_theme
from observatory.figure_layout import (Box, DASHED, RELATION_LABELS, ROLE_LABELS,
                                       UNDIRECTED, hits, render_readable_figure)
from observatory.render import render_figure
from observatory.store import ROOT, read_store

NS = {"s":"http://www.w3.org/2000/svg"}


def part(root, name):
    return root.findall(f".//*[@data-part='{name}']", NS)


def box(rect):
    return Box(*(float(rect.attrib[k]) for k in ("x","y","width","height")))


def words(el):
    return "".join(t.text or "" for t in el.findall(".//s:tspan", NS))


def verify(record, svg):
    root = ET.fromstring(svg)
    canvas = Box(0, 0, float(root.attrib["width"]), float(root.attrib["height"]))
    assert root.find("s:title",NS).text == record["title"]
    assert root.find("s:desc",NS).text == record["message"]
    assert all(float(t.attrib["font-size"]) >= 14 for t in root.findall(".//s:text",NS))
    assert not any(el.tag.split("}")[-1] in {"script","foreignObject","image"} for el in root.iter())
    if record["figure_kind"] == "quantitative":
        rows = part(root,"chart-row")
        assert len(rows) == len(record["data"])
        ratios = []
        for row, d in zip(rows,record["data"]):
            labels = row.findall("s:text",NS)
            assert words(labels[0]) == d["label"]
            assert Decimal(words(labels[1]).replace(",","")) == Decimal(str(d["value"]))
            bar = row.find("s:rect",NS)
            assert box(bar).inside(canvas)
            if d["value"] > 0:
                ratios.append(float(bar.attrib["width"])/float(d["value"]))
            else:
                assert float(bar.attrib["width"]) == 0
        if len(ratios)>1:
            assert max(ratios)-min(ratios) <= max(ratios)*0.001+0.001
        assert len(part(root,"axis")) == 3
    else:
        nodes = part(root,"node")
        assert len(nodes) == len(record["nodes"])
        assert {words(n.findall("s:text",NS)[1]) for n in nodes} == {n["label"] for n in record["nodes"]}
        assert all(box(n.find("s:rect",NS)).inside(canvas) for n in nodes)
        edges = record.get("edges",[])
        if root.attrib["data-layout"] == "graph":
            paths, labels = part(root,"edge"), part(root,"edge-label")
            assert len(paths) == len(labels) == len(edges)
            rects = [box(n.find("s:rect",NS)) for n in nodes]
            label_boxes = [box(n.find("s:rect",NS)) for n in labels]
            for i,b in enumerate(label_boxes):
                assert b.inside(canvas)
                assert not any(b.overlaps(c) for c in rects+label_boxes[:i])
            for path,label,edge in zip(paths,labels,edges):
                assert path.attrib["data-relation"] == edge["relation"]
                assert ("marker-end" in path.attrib) == (edge["relation"] not in UNDIRECTED)
                assert ("stroke-dasharray" in path.attrib) == (edge["relation"] in DASHED)
                pts = [tuple(map(float,p.split())) for p in re.findall(r"[ML](-?[\d.]+ -?[\d.]+)",path.attrib["d"])]
                assert len(pts)>=2
                for a,b in zip(pts,pts[1:]):
                    assert a[0] == b[0] or a[1] == b[1]
                    assert not any(hits(a,b,c) for c in rects+label_boxes)
                txt = [words(t) for t in label.findall("s:text",NS)]
                assert RELATION_LABELS[edge["relation"]] in txt
                if edge["label"]:
                    assert edge["label"] in txt
        else:
            assert root.attrib["data-layout"] == "relationship-list"
            assert len(part(root,"relation-row")) == len(edges)
            names = {n["id"]:n["label"] for n in record["nodes"]}
            for row,edge in zip(part(root,"relation-row"),edges):
                assert row.attrib["data-relation"] == edge["relation"]
                txt = words(row)
                assert names[edge["from"]] in txt and names[edge["to"]] in txt
                assert RELATION_LABELS[edge["relation"]] in txt and edge["label"] in txt
    return root.attrib["data-layout"]


def test_all_record_figures():
    style = resolve_theme()["figure_style"]
    core = read_store(ROOT / "data/core")
    demo = read_store(ROOT / "examples/demo/data")
    figures = [r for r in list(core.values())+list(demo.values()) if r["type"]=="figure"]
    assert figures
    layouts = {r["id"]: verify(r, render_figure(r,style=style)) for r in figures}
    assert layouts["fig-special-20261213-learning-loop"] == "graph"
    assert layouts["fig-202601-atlas-enterprise-integration"] == "graph"
    assert layouts["fig-202611-airoa-evaluation"] == "quantitative"


def test_quantitative_exact_values_and_zero():
    style = resolve_theme()["figure_style"]
    r = {"figure_kind":"quantitative","title":"精度","message":"仮想値の描画試験","unit":"%",
         "data":[{"label":"ゼロ","value":0},{"label":"小数","value":0.123456789},{"label":"比較","value":0.456789123}]}
    assert verify(r,render_readable_figure(r,style)) == "quantitative"
    r["data"]=[{"label":"ゼロ","value":0}]
    assert verify(r,render_readable_figure(r,style)) == "quantitative"


def test_long_labels_and_dense_graph_are_lossless():
    style = resolve_theme()["figure_style"]
    nodes = [{"id":f"n{i}","column":i%3,"row":i//3,"role":"knowledge","label":"非常に長い日本語の構成要素を確実に折り返して表示する"+str(i)} for i in range(6)]
    edges = [{"from":f"n{i}","to":f"n{j}","relation":"dependency","label":"長い関係の説明をすべて表示する"} for i in range(6) for j in range(i+1,6)]
    r={"figure_kind":"architecture","title":"密な構成","message":"描画試験","nodes":nodes,"edges":edges}
    assert verify(r,render_readable_figure(r,style)) in {"graph","relationship-list"}
