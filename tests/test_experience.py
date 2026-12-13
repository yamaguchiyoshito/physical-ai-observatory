from html import unescape
from copy import deepcopy
import json
import re
from pathlib import Path

import pytest

from observatory.experience import build_experience, select_records, safe_json
from observatory.store import (ROOT, CORE, ContractError, read_store,
                               write_json, key, record_path, references, validate_store)

DEMO = ROOT / 'examples/demo/data'


def persist(tmp_path, records):
    store=tmp_path/'store';store.mkdir()
    for r in records.values():write_json(store/record_path(r), r)
    return store


def payload(html):
    return json.loads(re.search(r'<script id="knowledge" type="application/json">(.*?)</script>', html, re.S)[1])


def test_preview_has_all_refs(tmp_path):
    out=tmp_path/'preview';result=build_experience(DEMO,'demo',out,preview=True)
    s=(out/'index.html').read_text();d=payload(s)
    assert result['records']==7 and result['products']==1 and result['figures']==1
    assert d['preview'] and d['mode']=='demo' and '架空データ' in s
    records={key(r):r for r in d['records']}
    assert all(x in records for r in records.values() for x in references(r))
    assert 'Content-Security-Policy' in s and "connect-src 'none'" in unescape(s)
    assert len(d['figures'])==1 and next(iter(d['figures'].values()))['svg'].startswith('data:image/svg+xml;base64,')


def test_real_core_preview(tmp_path):
    records=read_store(CORE)
    result=build_experience(CORE,'core',tmp_path/'preview',preview=True)
    assert result['records']==len(records)
    d=payload((tmp_path/'preview/index.html').read_text())
    assert d['record_count']==len(records)
    assert len(d['records'])==len(records)
    assert result['warnings']==validate_store(records,'core')


def test_empty_release_excludes_drafts(tmp_path):
    records=read_store(DEMO)
    for r in records.values():r['classification']='public'
    store=persist(tmp_path,records)
    out=tmp_path/'released';res=build_experience(store,'core',out)
    d=payload((out/'index.html').read_text())
    assert res['records']==0 and d['records']==[] and d['figures']=={} and d['latest']==[]
    assert not d['preview']


def test_approved_scope_and_stale(tmp_path):
    records=read_store(DEMO)
    for r in records.values():r['classification']='public'
    prd=records[('prd-demo-brief',1)]
    prd.update(status='approved',review_ref='human-review-fixture')
    records[('fig-demo-loop',1)]['status']='reviewed'
    assert validate_store(records,'core')==[]
    subset=select_records(records,False)
    assert key(prd) in subset and ('fig-demo-loop',1) in subset
    assert ('can-demo-unresolved',1) not in subset
    # Explicit draft dependency is not an approved release, even if the product
    # itself says approved. The graph's newest revision is also respected.
    fig=records[('fig-demo-loop',1)];fig['status']='draft'
    assert select_records(records,False)=={}
    fig['status']='reviewed'
    old=records[('clm-demo-release',1)];new=deepcopy(old);new['revision']=2
    records[key(new)]=new
    assert select_records(records,False)=={}


def test_inert_data_escapes_html(tmp_path):
    records=read_store(DEMO);bad='</script><script>window.injected=true</script>'
    records[('prd-demo-brief',1)]['title']=bad
    store=persist(tmp_path,records);out=tmp_path/'preview'
    build_experience(store,'demo',out,preview=True)
    s=(out/'index.html').read_text();d=payload(s)
    assert bad not in s and any(r['title']==bad for r in d['records'])
    assert json.loads(safe_json({'text':bad+'&\u2028'}))=={'text':bad+'&\u2028'}


def test_output_and_mode_guards(tmp_path):
    with pytest.raises(ContractError,match='overlay export'):
        build_experience(DEMO,'overlay',tmp_path/'a',preview=True)
    with pytest.raises(ContractError,match='explicit demo preview'):
        build_experience(DEMO,'demo',tmp_path/'b')
    with pytest.raises(ContractError,match='outside'):
        build_experience(DEMO,'demo',DEMO/'bad-output',preview=True)
    out=tmp_path/'out';out.mkdir();(out/'old-preview.html').write_text('draft')
    with pytest.raises(ContractError,match='new or empty'):
        build_experience(DEMO,'demo',out,preview=True)
    assert (out/'old-preview.html').read_text()=='draft'
