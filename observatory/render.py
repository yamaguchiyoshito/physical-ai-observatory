from __future__ import annotations

from html import escape as e
from math import hypot
from .figure_layout import render_readable_figure
from pathlib import Path
from urllib.parse import urlsplit

from .store import ROOT, ContractError, read_json, read_store, validate_store, latest, ancestors, stale_references

TOKENS = read_json(ROOT/'design/tokens.json')
COL = TOKENS['canvas']; BRAND = TOKENS['brand']; SEM = TOKENS['semantic']
FONT = "Noto Sans CJK JP, Hiragino Sans, Yu Gothic, sans-serif"


def h(x):
    return e(str(x), quote=True)


def wrap(text, length=16):
    # Character-based wrapping supports Japanese without whitespace. The conservative
    # widths below still need visual review for complex typography.
    return [text[i:i+length] for i in range(0,len(text),length)] or ['']


def text_lines(lines, x, y, *, size=15, color=None, anchor='start', weight='normal', line=20):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color or COL["ink"]}">'+''.join(f'<tspan x="{x}" dy="{0 if i==0 else line}">{h(t)}</tspan>' for i,t in enumerate(lines))+'</text>'


def render_figure(r, *, style=None):
    # Preserve legacy standalone output. The Experience renderer is a distinct
    # presentation of the same, already validated Figure IR.
    if style is not None and 'geometry' in style:
        return render_readable_figure(r, style)
    # Standalone render retains its legacy palette; Experience supplies tokens.
    ink = style["ink"] if style else COL["ink"]
    edge = style["edge"] if style else "#52665e"
    surface = style["surface"] if style else "white"
    track = style["track"] if style else "#e7ede9"
    series = style["bar"] if style else BRAND["secondary"]
    font = style["font"] if style else FONT
    roles = style["roles"] if style else SEM
    title=h(r['title']); msg=h(r['message'])
    fg=[]
    # SVG uses an explicit font family; no external images, scripts or fonts.
    if r['figure_kind']=='quantitative':
        width=760; height=92+len(r['data'])*52
        maxv=max(1,max(d['value'] for d in r['data']))
        fg.append(text_lines([r['unit']],710,35,size=14,anchor='end',color=ink))
        for i,d in enumerate(r['data']):
            y=54+i*52; bar=350*d['value']/maxv
            fg.append(text_lines(wrap(d['label'],18),20,y+15,size=13,line=15,color=ink))
            fg.append(f'<rect x="285" y="{y}" width="350" height="23" rx="3" fill="{track}"/>')
            fg.append(f'<rect x="285" y="{y}" width="{bar:.2f}" height="23" rx="3" fill="{series}"/>')
            fg.append(text_lines([f"{d['value']:,.4g}"],735,y+17,size=14,anchor='end',weight='bold',color=ink))
    else:
        # Explicit layout cells are semantic coordinates, not hard-coded style.
        # Route edges first so the nodes cover line endpoints.
        nodes=r['nodes']; bw,bh=168,84; dx,dy=210,142; margin=22
        width=max(420,2*margin+(max(n['column'] for n in nodes))*dx+bw)
        height=2*margin+max(n['row'] for n in nodes)*dy+bh+16
        pos={n['id']:(margin+n['column']*dx+bw/2,margin+n['row']*dy+bh/2) for n in nodes}
        fg.append(f'<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 z" fill="{edge}"/></marker></defs>')
        for ed in r.get('edges',[]):
            ax,ay=pos[ed['from']]; bx,by=pos[ed['to']]; vx,vy=bx-ax,by-ay
            scale=1/max(abs(vx)/(bw/2),abs(vy)/(bh/2))
            x1,y1=ax+vx*scale,ay+vy*scale; x2,y2=bx-vx*scale,by-vy*scale
            dash=' stroke-dasharray="5 4"' if ed['relation'] in {'feedback','correlation','association'} else ''
            arrow='' if ed['relation'] in {'correlation','association','comparison'} else ' marker-end="url(#arrow)"'
            fg.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" fill="none" stroke="{edge}" stroke-width="1.4"{dash}{arrow}/>')
            label=ed['label'] or ed['relation']
            if label:
                mx,my=(x1+x2)/2,(y1+y2)/2
                # Use a real background, not paint-order, which PNG renderers may ignore.
                lw=max(24,sum(10 if ord(c)>127 else 5.5 for c in label)+10)
                fg.append(f'<rect x="{mx-lw/2:.1f}" y="{my-9:.1f}" width="{lw:.1f}" height="18" rx="3" fill="{surface}"/>')
                fg.append(f'<text x="{mx:.1f}" y="{my+4:.1f}" text-anchor="middle" font-size="10" fill="{ink}">{h(label)}</text>')
        for n in nodes:
            cx,cy=pos[n['id']]; c=roles[n['role']]
            fill = style["tints"][n["role"]] if style else c
            opacity = "1" if style else "0.08"
            border = ' stroke-dasharray="5 4"' if style and n["role"] == "hypothesis" else ""
            fg.append(f'<rect x="{cx-bw/2}" y="{cy-bh/2}" width="{bw}" height="{bh}" rx="8" fill="{fill}" fill-opacity="{opacity}" stroke="{c}" stroke-width="1.4"{border}/>')
            lines=wrap(n['label'],11)
            fg.append(text_lines(lines,cx,cy-(len(lines)-1)*9+5,size=14,anchor='middle',weight='bold',line=18,color=ink))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{msg}" '
            f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" font-family="{h(font)}">'
            f'<title>{title}</title><desc>{msg}</desc><rect width="100%" height="100%" fill="{surface}"/>'
            +''.join(fg)+'</svg>')


def render(store: Path, mode, out: Path, *, preview=False, png=False):
    if mode=='overlay':
        raise ContractError('organization-specific publishing is disabled in this MVP')
    if mode=='demo' and not preview:
        raise ContractError('demo data can only be rendered in preview mode')
    if out.resolve().is_relative_to(store.resolve()):
        raise ContractError('render output must be outside record store')
    records=read_store(store)
    warnings=validate_store(records,mode)
    current=latest(records)
    products=[r for r in current.values() if r['type']=='product' and
              (preview or (r['status']=='approved' and not stale_references(r,records)))]
    products.sort(key=lambda r:(r['period']['end'],r['title']),reverse=True)
    entities=[r for r in current.values() if r['type']=='entity' and
              (preview or r['status'] in {'verified','established','deprecated'})]
    entities.sort(key=lambda r:r['canonical_name'].casefold())
    out.mkdir(parents=True,exist_ok=True)
    figs=out/'figures';figs.mkdir(exist_ok=True)
    rendered={}

    def fig_markup(r):
        k=(r['id'],r['revision'])
        if k not in rendered:
            svg=render_figure(r)
            name=f'{r["id"]}.v{r["revision"]}'
            (figs/f'{name}.svg').write_text(svg,encoding='utf-8')
            if png:
                try:
                    import cairosvg
                except ImportError as ex:
                    raise ContractError('PNG rendering requires the render extra') from ex
                cairosvg.svg2png(bytestring=svg.encode('utf-8'),write_to=str(figs/f'{name}.png'),scale=1.5)
            # Make embedded SVG marker IDs unique across an HTML document.
            # The document also references the generated, reusable SVG/PNG files.
            rendered[k]=svg
        return rendered[k]

    def citations(r):
        srcs=[records[k] for k in sorted(ancestors(r,records)) if records[k]['type']=='source']
        if not srcs: return ''
        return '<ul class="sources">'+''.join(f'<li><a href="{h(s["url"])}" rel="noopener noreferrer">{h(s["title"])}</a> · {h(s["publisher"])} · {h(s["published_on"] or "日付未確認")} · {h(s["source_kind"])} / {h(s["status"])}</li>' for s in srcs)+'</ul>'

    labels={'fact':'事実','analysis':'考察','hypothesis':'仮説','action':'行動案','context':'背景'}
    parts=[]
    for r in products:
        stale=stale_references(r,records)
        parts.append(f'<article id="{h(r["id"])}"><div class="eyebrow">{h(r["profile"])} / {h(r["status"])} / {h(r["period"]["start"])} — {h(r["period"]["end"])}</div><h2>{h(r["title"])}</h2>')
        if stale: parts.append('<p class="warning">参照先に新しい版があります。公開前に再評価してください。</p>')
        for sec in r['sections']:
            parts.append(f'<h3>{h(sec["heading"])}</h3>')
            for b in sec['blocks']:
                parts.append(f'<p><span class="kind {h(b["kind"])}">{labels[b["kind"]]}</span> {h(b["text"])}</p>')
                if b['refs']: parts.append('<div class="refs">'+h(' / '.join(f"{x['id']}.v{x['revision']}" for x in b['refs']))+'</div>')
        for i,x in enumerate(r['figure_refs']):
            f=records[(x['id'],x['revision'])]; name=f'{f["id"]}.v{f["revision"]}'
            svg=fig_markup(f).replace('id="arrow"',f'id="arrow-{r["id"]}-{i}"').replace('url(#arrow)',f'url(#arrow-{r["id"]}-{i})')
            parts.append(f'<figure><h4>Fig.{i+1} {h(f["title"])}</h4>{svg}<figcaption>{h(f["caption"])} · {h(f["evidence_type"])} · {h(f["status"])}</figcaption><p class="refs"><a href="figures/{h(name)}.svg">SVG</a>'+ (f' · <a href="figures/{h(name)}.png">PNG</a>' if png else '')+'</p></figure>')
        parts.append('<h3>根拠資料</h3>'+citations(r)+'</article>')
    lex=[]
    for r in entities:
        lex.append(f'<section class="entity" id="{h(r["id"])}"><div class="eyebrow">{h(r["entity_type"])} / {h(r["status"])}</div><h3>{h(r["canonical_name"])}</h3><p>{h(r["definition"])}</p><div class="refs">{h(" / ".join(r["aliases"]))}</div>{citations(r)}</section>')
    notice = ('架空データによるUI・処理の検証用。実在の研究・企業・性能を示しません。' if mode=='demo' else
              'プレビュー。未承認の候補を含みます。' if preview else '承認済み・現行参照の知識プロダクトのみ。')
    html=f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Physical AI Observatory</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:{COL['background']};color:{COL['ink']};font-family:system-ui,sans-serif;line-height:1.75}}
    main{{max-width:980px;margin:auto;padding:24px}}header{{border-bottom:1px solid {COL['border']};padding:26px 0 20px}}h1{{font-size:clamp(28px,5vw,48px);line-height:1.1;letter-spacing:-.04em;margin:10px 0;color:{BRAND['primary']}}}
    h2{{line-height:1.4;margin-top:.35em}}h3{{margin-top:1.35em}}p{{overflow-wrap:anywhere}}.eyebrow,.refs,figcaption,.sources{{color:{COL['muted']};font-size:.88em;overflow-wrap:anywhere}}
    .notice,.warning{{border-left:3px solid {BRAND['accent']};padding:8px 12px;background:#f4f0eb}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin:20px 0}}a{{color:{BRAND['primary']};text-decoration:underline;text-underline-offset:3px}}
    article,.entity{{background:white;border:1px solid {COL['border']};border-radius:10px;padding:24px;margin:16px 0}}.kind{{font-size:.82em;font-weight:bold;display:inline-block;padding-right:7px;white-space:nowrap;color:{SEM['knowledge']}}}.hypothesis{{color:{SEM['hypothesis']}}}.action{{color:{SEM['opportunity']}}}figure{{margin:20px 0;padding:12px;border:1px solid {COL['border']};border-radius:8px}}svg{{max-width:100%;height:auto;display:block;margin:10px auto}}.lexicon{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px}}.entity{{margin:0;padding:18px}}footer{{border-top:1px solid {COL['border']};margin-top:24px;padding:16px 0}}@media(max-width:600px){{main{{padding:14px}}article{{padding:16px}}}}
    </style></head><body><main><header><div class="eyebrow">KNOWLEDGE / INTELLIGENCE / ACTION</div><h1>Physical AI<br>Observatory.</h1><p>Observe the world. Reveal its structure. Enable action.</p><p class="notice">{h(notice)}</p></header><nav><a href="#reports">Reports</a><a href="#lexicon">Living Lexicon</a></nav><h2 id="reports">Knowledge Products <small>({len(products)})</small></h2>{''.join(parts) if parts else '<p>表示可能なレポートはまだありません。</p>'}<h2 id="lexicon">Living Lexicon <small>({len(entities)})</small></h2><div class="lexicon">{''.join(lex) if lex else '<p>登録済み語彙はまだありません。</p>'}</div><footer class="refs">Foundation MVP · Git-native knowledge · {h(mode)}</footer></main></body></html>'''
    (out/'index.html').write_text(html,encoding='utf-8')
    return {'products':len(products),'entities':len(entities),'figures':len(rendered),'warnings':warnings,'preview':preview}
