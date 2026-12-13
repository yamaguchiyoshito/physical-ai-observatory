from copy import deepcopy
from datetime import date
from pathlib import Path
import json

import pytest
from observatory.store import (ROOT, ContractError, read_store, validate_store, write_json,
                               ref, key, record_path, impacted, stale_references, read_json)
from observatory.production import prepare, ingest
from observatory.render import render
from scripts.prepare_scheduled import period_dates

DEMO=ROOT/'examples/demo/data'

@pytest.fixture
def records():
    return read_store(DEMO)


def persist(path, records):
    path.mkdir(parents=True,exist_ok=True)
    for r in records.values():
        write_json(path/record_path(r),r)
    return path


def test_empty_core():
    assert validate_store(read_store(ROOT/'data/core'),'core')==[]


def test_demo_schema(records):
    assert len(records)==7 and validate_store(records,'demo')==[]


def test_demo_not_core(records):
    with pytest.raises(ContractError,match='classification'):
        validate_store(records,'core')


def test_reference_missing(records):
    records.pop(('src-demo-example',1))
    with pytest.raises(ContractError,match='unresolved reference'):
        validate_store(records,'demo')


def test_duplicate_source(records):
    r=deepcopy(records[('src-demo-example',1)])
    r['id']='src-duplicate'
    records[key(r)]=r
    with pytest.raises(ContractError,match='duplicate source URL'):
        validate_store(records,'demo')


def test_fact_needs_evidence(records):
    records[('prd-demo-brief',1)]['sections'][0]['blocks'][0]['refs']=[]
    with pytest.raises(ContractError,match='fact needs claim reference'):
        validate_store(records,'demo')


def test_verified_claim_needs_evidence(records):
    records[('clm-demo-release',1)]['evidence']=[]
    with pytest.raises(ContractError,match='needs evidence'):
        validate_store(records,'demo')


def test_bad_figure_edge(records):
    records[('fig-demo-loop',1)]['edges'][0]['to']='unknown'
    with pytest.raises(ContractError,match='invalid edge endpoints'):
        validate_store(records,'demo')


def test_revision_gaps(records):
    r=deepcopy(records[('clm-demo-release',1)])
    r['revision']=3
    records[key(r)]=r
    with pytest.raises(ContractError,match='revision gap'):
        validate_store(records,'demo')


def test_correction_impact(records):
    r=deepcopy(records[('clm-demo-release',1)])
    r['revision']=2
    r['status']='disputed'
    records[key(r)]=r
    validate_store(records,'demo')
    affected={x['id'] for x in impacted(records,'clm-demo-release')}
    assert {'evt-demo-release','fig-demo-loop','prd-demo-brief'} <= affected
    assert ('clm-demo-release',1) in stale_references(records[('prd-demo-brief',1)],records)


def test_alias_ambiguity(records):
    r=deepcopy(records[('ent-demo-model',1)])
    r['id']='ent-other-model'
    records[key(r)]=r
    assert 'entity name ambiguity' in validate_store(records,'demo')[0]


def test_prepare_deterministic(tmp_path,records):
    store=persist(tmp_path/'store',records)
    args=(store,'demo','daily','2026-12-01','2026-12-01','2026-12-01')
    a,_=prepare(*args,tmp_path/'a')
    b,_=prepare(*args,tmp_path/'b')
    assert a==b
    assert 'constitution/constitution.md' in {x['path'] for x in a['config_files']}
    assert (tmp_path/'a'/'watchlist.json').exists()
    assert len(a['context_refs'])==len(records)


def bundle_fixture(tmp_path,records):
    store=tmp_path/'store';store.mkdir()
    m,_=prepare(store,'demo','daily','2026-12-01','2026-12-01','2026-12-01',tmp_path/'req')
    p=records[('prd-demo-brief',1)]
    p['manifest_id']=m['run_id']
    b={'schema_version':'1.0','run_id':m['run_id'],'model':p['model'],'records':list(records.values())}
    path=tmp_path/'bundle.json';write_json(path,b)
    return store,tmp_path/'req'/'manifest.json',path,tmp_path/'runs'


def test_ingest_idempotent(tmp_path,records):
    store,m,b,runs=bundle_fixture(tmp_path,records)
    result=ingest(store,'demo',m,b,runs)
    assert result['added']==7
    assert ingest(store,'demo',m,b,runs)['idempotent']
    assert len(read_store(store))==7


def test_ingest_rejects_approved_product(tmp_path,records):
    store,m,b,runs=bundle_fixture(tmp_path,records)
    x=read_json(b)
    next(r for r in x['records'] if r['type']=='product')['status']='approved'
    write_json(b,x)
    with pytest.raises(ContractError,match='must be draft'):
        ingest(store,'demo',m,b,runs)
    assert not read_store(store)


def test_ingest_snapshot_conflict(tmp_path,records):
    store,m,b,runs=bundle_fixture(tmp_path,records)
    s=records[('src-demo-example',1)]
    write_json(store/record_path(s),s)
    with pytest.raises(ContractError,match='snapshot changed'):
        ingest(store,'demo',m,b,runs)


def test_ingest_manifest_tamper(tmp_path,records):
    store,m,b,runs=bundle_fixture(tmp_path,records)
    x=read_json(m);x['as_of']='2026-12-02';write_json(m,x)
    with pytest.raises(ContractError,match='identity mismatch'):
        ingest(store,'demo',m,b,runs)


def test_render_preview(tmp_path):
    result=render(DEMO,'demo',tmp_path/'site',preview=True)
    assert result['products']==1 and result['figures']==1
    html=(tmp_path/'site'/'index.html').read_text()
    assert '架空データ' in html and 'Living Lexicon' in html
    assert (tmp_path/'site'/'figures'/'fig-demo-loop.v1.svg').exists()
    with pytest.raises(ContractError,match='preview mode'):
        render(DEMO,'demo',tmp_path/'public')


def test_render_escape(tmp_path,records):
    records[('prd-demo-brief',1)]['title']='<script>alert(1)</script>'
    store=persist(tmp_path/'store',records)
    render(store,'demo',tmp_path/'site',preview=True)
    html=(tmp_path/'site'/'index.html').read_text()
    assert '<script>alert' not in html and '&lt;script&gt;' in html


def test_jst_periods():
    assert period_dates('daily',date(2027,1,1))==('2026-12-31','2026-12-31','2027-01-01')
    assert period_dates('weekly',date(2026,12,18))==('2026-12-11','2026-12-17','2026-12-18')
    assert period_dates('monthly',date(2024,3,1))==('2024-02-01','2024-02-29','2024-03-01')
