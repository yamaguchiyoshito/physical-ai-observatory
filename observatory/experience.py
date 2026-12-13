"""Build an offline, read-only knowledge explorer from versioned records."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path

from .render import render_figure
from xml.etree import ElementTree
from .design_theme import resolve_theme
from .reader import figure_placements
from .store import (ROOT, JST, ContractError, ancestors, key, latest, read_json,
                    read_store, stale_references, validate_store)

ASSETS = ROOT / 'design' / 'experience'
# An approved product is the release root. Do not silently release its draft
# dependencies or a separate, unapproved collection of metadata.
RELEASE_STATES = {
    'source': {'verified'}, 'claim': {'verified'}, 'event': {'verified'},
    'entity': {'verified', 'established'}, 'relation': {'verified'},
    'figure': {'reviewed'}, 'insight': {'reviewed'},
    'hypothesis': {'proposed', 'testing', 'supported', 'refuted', 'dormant'},
    'product': {'approved'},
}


def rid(r):
    return f"{r['id']}.v{r['revision']}"


def select_records(records, preview):
    if preview:
        return dict(records)
    selected = set()
    for r in latest(records).values():
        if r['type'] != 'product' or r['status'] != 'approved' or stale_references(r, records):
            continue
        closure = {key(r)} | ancestors(r, records)
        if all(records[k]['classification'] == 'public' and
               records[k]['status'] in RELEASE_STATES.get(records[k]['type'], set())
               for k in closure):
            selected.update(closure)
    return {k: records[k] for k in sorted(selected)}


def safe_json(obj):
    # Prevent data from breaking out of the inert application/json element.
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
            .replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
            .replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))


def csp_hash(s):
    return 'sha256-' + base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode('ascii')


def build_experience(store: Path, mode: str, out: Path, *, preview=False, png=False, notice=None, hidden_views=()):
    if mode not in {'core', 'demo'} or (mode == 'demo' and not preview):
        raise ContractError('experience requires core or explicit demo preview; overlay export is disabled')
    if out.resolve().is_relative_to(store.resolve()) or out.resolve() == ROOT.resolve():
        raise ContractError('experience output must be outside the record store and repository root')
    # A fresh directory prevents draft artifacts surviving a later approved-only build.
    if out.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise ContractError('experience output directory must be new or empty')
    records = read_store(store)
    warnings = validate_store(records, mode)
    visible = select_records(records, preview)
    current = latest(visible)
    out.mkdir(parents=True, exist_ok=True)
    theme = resolve_theme()
    figures = {}
    for k, r in sorted(visible.items()):
        if r['type'] != 'figure':
            continue
        svg = render_figure(r, style=theme['figure_style'])
        name = rid(r)
        # SVG is generated from validated IR. No external SVG/script accepted.
        root = ElementTree.fromstring(svg)
        figures[name] = {'svg': 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode('utf-8')).decode('ascii'),
                         'width': float(root.attrib['width']), 'height': float(root.attrib['height'])}
        if png:
            try:
                import cairosvg
            except ImportError as exc:
                raise ContractError('PNG rendering requires the render extra') from exc
            folder = out / 'figures'; folder.mkdir(exist_ok=True)
            cairosvg.svg2png(bytestring=svg.encode('utf-8'), write_to=str(folder / f'{name}.png'), scale=1.5)
            figures[name]['png'] = f'figures/{name}.png'
    presentation = dict(theme['presentation'])
    revision = os.environ.get('GITHUB_SHA', '')
    if re.fullmatch(r'[0-9a-f]{40}', revision):
        presentation['build_revision'] = revision
    if hidden_views:
        # Navigation only: records, states and evidence in the payload are unchanged.
        known = {v['id'] for g in presentation['navigation'] for v in g['views']}
        if not set(hidden_views) < known:
            raise ContractError('unknown or all views hidden')
        presentation['navigation'] = [
            {**g, 'views': kept} for g in presentation['navigation']
            if (kept := [v for v in g['views'] if v['id'] not in hidden_views])]
    data = {
        'schema_version': '1.0', 'mode': mode, 'preview': preview,
        'as_of': max((datetime.fromisoformat(r['recorded_at'].replace('Z','+00:00')).astimezone(JST).date().isoformat() for r in visible.values()), default=None),
        'presentation': {**presentation, 'figure_placements': figure_placements(visible)},
        'counts': dict(sorted(Counter(r['type'] for r in current.values()).items())),
        'record_count': len(visible), 'latest': [rid(r) for r in sorted(current.values(), key=lambda r:r['id'])],
        'records': [r for k, r in sorted(visible.items())],
        'figures': figures,
        'stale': [rid(r) for r in current.values() if stale_references(r, visible)] if preview else [],
    }
    css = theme['css'] + (ASSETS/'app.css').read_text(encoding='utf-8') + '\n' + (ASSETS/'reader.css').read_text(encoding='utf-8') + '\n' + (ASSETS/'exploration.css').read_text(encoding='utf-8') + '\n' + (ASSETS/'reading-focus.css').read_text(encoding='utf-8') + '\n' + (ASSETS/'components.css').read_text(encoding='utf-8')
    js = (ASSETS/'app.js').read_text(encoding='utf-8')
    if '</script' in js.lower() or '</style' in css.lower():
        raise ContractError('unsafe trusted template terminator')
    notice = notice or ('架空データ・検証専用' if mode=='demo' else '非公開プレビュー・未承認を含む' if preview else '承認済みの知識のみ')
    policy = (f"default-src 'none'; script-src '{csp_hash(js)}'; style-src '{csp_hash(css)}'; "
              "img-src data: file: 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
    # The JSON script is inert; the only executable script is the hash-pinned local app.
    html = f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{escape(policy, quote=True)}"><title>Physical AI Observatory — Knowledge Explorer</title><style>{css}</style></head>
<body><a class="skip" href="#main">本文へ移動</a><div class="shell"><aside class="rail" aria-label="閲覧メニュー">
<header class="rail-header"><div class="brand"><div class="brand-mark" aria-hidden="true">◎</div><div><div class="brand-name">Physical AI Observatory</div><div class="brand-subtitle">Knowledge Experience</div></div></div><button id="nav-toggle" type="button" aria-controls="nav" aria-expanded="false" class="nav-toggle">メニュー</button></header>
<div class="rail-meta"><span class="mode-label">{escape(notice)}</span><small id="snapshot"></small></div>
<nav id="nav" aria-label="ビュー" data-open="false"></nav></aside>
<main id="main" tabindex="-1"><div class="topbar"><div class="search"><label for="search" class="sr-only">知識横断検索</label><div class="search-field"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M15.4 15.4 L20 20" fill="none" stroke="currentColor" stroke-width="1.6"/></svg><input id="search" type="search" placeholder="企業・技術・略語・研究…" autocomplete="off"><button id="clear-search" type="button" aria-label="検索をクリア" title="検索をクリア">×</button></div></div></div>
<div class="workspace"><section id="content" aria-label="閲覧結果"></section><aside id="detail" aria-label="知識の詳細" hidden></aside></div></main></div>
<noscript>この探索ビューにはJavaScriptが必要です。既存の静的レポートは python -m observatory render で生成できます。</noscript>
<script id="knowledge" type="application/json">{safe_json(data)}</script><script>{js}</script></body></html>'''
    (out/'index.html').write_text(html, encoding='utf-8')
    return {'records':len(visible),'products':data['counts'].get('product',0),
            'entities':data['counts'].get('entity',0),'figures':len(figures),'preview':preview,'warnings':warnings}
