"""Capture reproducible public-view screenshots and structural density, not user analytics."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

VIEWS = {"today": "概要", "timeline": "タイムライン", "reports": "レポート",
         "lexicon": "用語集", "players": "プレイヤー"}
WIDTHS = (390, 1440)
METRICS = """() => {
  const visible = n => {const r=n.getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth;};
  const elements = q => Array.from(document.querySelectorAll(q)).filter(visible);
  const structural = '.panel>h2,.rows,.edition-item,.feature,.reading-lead,.report-list,.report-item,.dictionary-list,.dictionary-entry,.player-entry,.timeline-entry-body,.reader-section>h2,.reader-meta,.reader-toc,.reader-figure';
  const borders = elements(structural).reduce((count,n)=>{const s=getComputedStyle(n);return count+['Top','Right','Bottom','Left'].filter(k=>parseFloat(s['border'+k+'Width'])>0).length;},0);
  return {viewport_glyphs:elements('.shell .ui-glyph').length,
          viewport_structural_border_edges:borders,
          viewport_category_tags:elements('.category-tag,.profile-label').length,
          viewport_controls:elements('#content button,#content a,#content select').length,
          reader_kind_labels:document.querySelectorAll('.reader-kind').length,
          reader_paragraphs:document.querySelectorAll('.reader-paragraph').length,
          horizontal_overflow:document.documentElement.scrollWidth>innerWidth};
}"""


def capture(browser, site: Path, out: Path):
    html = (site / "index.html").read_text(encoding="utf-8")
    out.mkdir(parents=True, exist_ok=True)
    metrics = {}
    data = None
    for width in WIDTHS:
        page = browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
        page.set_content(html)
        payload = page.evaluate('JSON.parse(document.getElementById("knowledge").textContent)')
        data = payload
        assert all(r["classification"] == "public" for r in data["records"])
        assert {v["id"] for g in data["presentation"]["navigation"] for v in g["views"]} == set(VIEWS)
        products = [r for r in data["records"] if r["type"] == "product"]
        routes = [(key, "view="+key) for key in VIEWS]
        if products:
            # Prefer a report with repeated semantic kinds so the comparison measures grouping.
            selected = max(products, key=lambda r: (sum(sum(1 for i,b in enumerate(s["blocks"]) if i and b["kind"] == s["blocks"][i-1]["kind"]) for s in r["sections"]), r["id"], r["revision"]))
            routes.append(("reader", "view=reports&record="+selected["id"]+".v"+str(selected["revision"])))
        for name, route in routes:
            page.evaluate("(route)=>location.hash=route", route)
            if name == "reader":
                expect(page.locator(".reader-article h1")).to_be_visible()
            else:
                expect(page.locator("#content h1")).to_have_text(VIEWS[name])
            page.evaluate("window.scrollTo(0,0)")
            page.evaluate("document.fonts.ready")
            key = f"{width}-{name}"
            metrics[key] = page.evaluate(METRICS)
            assert not metrics[key]["horizontal_overflow"], key
            page.screenshot(path=str(out / (key + ".png")), animations="disabled")
        page.close()
    return data, metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        baseline, before = capture(browser, args.baseline, args.out / "before")
        current, after = capture(browser, args.site, args.out / "after")
        browser.close()
    assert baseline["records"] == current["records"], "comparison must use identical record revisions"
    assert baseline["preview"] == current["preview"]
    assert before.keys() == after.keys()
    for key in before:
        assert before[key]["reader_paragraphs"] == after[key]["reader_paragraphs"]
    delta = {key: {metric: after[key][metric]-before[key][metric] for metric in before[key] if metric != "horizontal_overflow"} for key in before}
    result = {"scope": "public Core, identical records; structural measurements only", "before": before, "after": after, "delta": delta}
    (args.out / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
