"""Inspect actual SVG text bounds and capture native-size Figures in Chromium.

Reads only the already selected generated payload. No external fetching.
"""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

BOUNDS = """() => {
  const root=document.querySelector('svg'), canvas=root.viewBox.baseVal;
  const texts=[...root.querySelectorAll('text')];
  const box=el=>{const r=el.getBBox();return {x:r.x,y:r.y,w:r.width,h:r.height}};
  const inside=(b,c,t=1.5)=>b.x>=c.x-t&&b.y>=c.y-t&&b.x+b.w<=c.x+c.w+t&&b.y+b.h<=c.y+c.h+t;
  const issues=[];
  for(const t of texts){
    if(parseFloat(t.getAttribute('font-size'))<14)issues.push('font-size '+t.textContent);
    if(!inside(box(t),{x:canvas.x,y:canvas.y,w:canvas.width,h:canvas.height}))issues.push('canvas '+t.textContent);
  }
  for(const group of root.querySelectorAll('[data-part=node],[data-part=edge-label]')){
    const rect=group.querySelector('rect');
    for(const t of group.querySelectorAll('text'))if(!inside(box(t),box(rect)))issues.push('box '+t.textContent);
  }
  for(let i=0;i<texts.length;i++)for(let j=0;j<i;j++){
    const a=box(texts[i]),b=box(texts[j]);
    if(Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)>2&&Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)>2)
      issues.push('text overlap '+texts[i].textContent+' / '+texts[j].textContent);
  }
  return {layout:root.dataset.layout,width:canvas.width,height:canvas.height,min_font:Math.min(...texts.map(t=>parseFloat(t.getAttribute('font-size')))),text_nodes:texts.length,issues};
}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    metrics={}
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
        page.set_content((args.site/"index.html").read_text(encoding="utf-8"))
        data=page.evaluate('JSON.parse(document.getElementById("knowledge").textContent)')
        assert all(r["classification"]=="public" for r in data["records"]), "public review only"
        for key, asset in data["figures"].items():
            svg=base64.b64decode(asset["svg"].split(",",1)[1]).decode("utf-8")
            page.set_content('<html lang="ja"><head><meta charset="utf-8"><style>body{margin:0}</style></head><body>'+svg+'</body></html>')
            page.evaluate("document.fonts.ready")
            result=page.evaluate(BOUNDS)
            metrics[key]=result
            # Capture the generated figure itself, not a mock-up.
            page.locator("svg").screenshot(path=str(args.out/(key+".png")))
        browser.close()
    (args.out/"metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    summary={k:sum(x["layout"]==k for x in metrics.values()) for k in ("graph","quantitative","relationship-list")}
    failures={k:m["issues"] for k,m in metrics.items() if m["issues"]}
    print(json.dumps({"figures":len(metrics),"layouts":summary,"failures":failures},ensure_ascii=False))
    assert not failures, failures


if __name__=="__main__":
    main()
