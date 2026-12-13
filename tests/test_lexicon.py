from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest

from observatory.lexicon import (LexiconIndex, normalize_name, propose_mentions, observation_plan,
                                 vocabulary_delta, guard_ai_lexicon, allocate_budget)
from observatory.store import ROOT, CORE, ContractError, read_store, read_json, key, digest, validate_store, write_json
from observatory.production import prepare

DAY='2026-12-01'
TIME=DAY+'T12:00:00+09:00'

@pytest.fixture
def records():
    return read_store(ROOT/'examples/demo/data')


def mention(records, term, typ='technology', **kw):
    return {'term':term,'proposed_type':typ,'context':'検証用の言及',
            'evidence':[deepcopy(records[('ent-demo-model',1)]['evidence'][0])],**kw}


def test_alias_and_nfkc(records):
    idx=LexiconIndex(records,DAY)
    assert normalize_name('Ｄｅｍｏ　Ｏｎｅ')=='demo one'
    assert idx.lookup('Ｄｅｍｏ　Ｏｎｅ','model')['outcome']=='name-match-review'
    assert idx.lookup('Demo-2','model')['outcome']=='unrecognized'


def test_identity_requires_no_contradiction(records):
    e=records[('ent-demo-model',1)]
    e['identity_uris']=['https://example.org/model/demo1']
    idx=LexiconIndex(records,DAY)
    assert idx.lookup('Demo One','model','https://example.org/model/demo1/')['outcome']=='identity-match'
    assert idx.lookup('Demo One','product','https://example.org/model/demo1')['outcome']=='ambiguous-review'
    assert idx.lookup('Demo One','model','https://example.org/model/demo2')['outcome']=='ambiguous-review'


def test_ambiguity_never_auto_merges(records):
    other=deepcopy(records[('ent-demo-model',1)]);other['id']='ent-demo-other';records[key(other)]=other
    result=propose_mentions(records,'demo',[mention(records,'Demo One','model')],DAY,TIME)
    assert len(result['proposed_records'])==1
    assert len(result['proposed_records'][0]['possible_matches'])==2
    assert result['proposed_records'][0]['status']=='candidate'


def test_candidate_stable_id_and_no_duplicate(records):
    before=digest(records)
    mentions=[mention(records,'新技術 A'),mention(records,'新技術　Ａ')]
    result=propose_mentions(records,'demo',mentions,DAY,TIME)
    assert len(result['proposed_records'])==1 and digest(records)==before
    candidate=result['proposed_records'][0]
    assert candidate['id'].startswith('can-lex-')
    updated=records|{key(candidate):candidate}
    assert not propose_mentions(updated,'demo',mentions,DAY,TIME)['proposed_records']


def test_candidate_add_evidence_as_revision(records):
    first=propose_mentions(records,'demo',[mention(records,'新技術 A')],DAY,TIME)['proposed_records'][0]
    m=mention(records,'新技術 A');m['evidence'][0]['locator']='別段落'
    updated=records|{key(first):first}
    second=propose_mentions(updated,'demo',[m],DAY,DAY+'T13:00:00+09:00')['proposed_records'][0]
    assert second['id']==first['id'] and second['revision']==2 and len(second['evidence'])==2
    assert validate_store(updated|{key(second):second},'demo')==[]


def test_existing_known_name_is_not_new_record(records):
    result=propose_mentions(records,'demo',[mention(records,'Demo One','model')],DAY,TIME)
    assert result['resolutions'][0]['outcome']=='name-match-review'
    assert not result['proposed_records']


def test_staged_source_in_same_bundle(records):
    s=deepcopy(records[('src-demo-example',1)]);s['id']='src-demo-new';s['url']='https://example.org/new'
    m=mention(records,'New model','model');m['evidence'][0]['source']={'id':s['id'],'revision':1}
    with pytest.raises(ContractError,match='verified source'):
        propose_mentions(records,'demo',[m],DAY,TIME)
    result=propose_mentions(records,'demo',[m],DAY,TIME,[s])
    assert len(result['proposed_records'])==1
    assert result['snapshot_digest']==digest(records)
    assert result['staged_source_refs']==[{'id':s['id'],'revision':1}]
    assert validate_store(records|{key(s):s}|{key(r):r for r in result['proposed_records']},'demo')==[]


def test_no_future_leakage(records):
    assert not LexiconIndex(records,'2026-11-30').entities
    with pytest.raises(ContractError,match='historical replay'):
        propose_mentions(records,'demo',[],'2026-11-30','2026-11-30T12:00:00+09:00')


def test_budget_and_rotation(records):
    idx=LexiconIndex(records,DAY)
    cfg=read_json(ROOT/'config/lexicon.json');obs=read_json(ROOT/'config/observation.json')
    plan=observation_plan(idx,DAY,cfg,obs)
    assert plan['effective_slots']=={'established':21,'strategy':0,'exploration':9}
    assert plan['actual_slots']['strategy']==0
    assert plan['actual_slots']['exploration']>=1
    assert len(plan['queries'])+plan['unallocated_slots']==plan['query_budget']
    assert len({q['query'] for q in plan['queries']})==len(plan['queries'])
    assert allocate_budget(30,{'established':50,'strategy':0,'exploration':20})==plan['effective_slots']


def test_deltas_use_recorded_date_separately_from_event(records):
    evt=next(r for r in records.values() if r['type']=='event')
    evt['occurred_on']='2026-11-01';evt['published_on']='2026-11-02'
    delta=vocabulary_delta(LexiconIndex(records,DAY),'2026-11-01','2026-11-30',DAY)
    assert not delta['recorded_changes'] and len(delta['period_events'])==1
    assert delta['event_associations']


def test_semantic_rewrites_blocked(records):
    r=deepcopy(records[('ent-demo-model',1)]);r['revision']=2;r['definition']='意味を変える'
    with pytest.raises(ContractError,match='human-reviewed PR'):guard_ai_lexicon(records,{key(r):r})
    r['definition']=records[('ent-demo-model',1)]['definition'];r['aliases'].append('Demo extra')
    guard_ai_lexicon(records,{key(r):r})


def test_new_duplicate_name_blocked(records):
    r=deepcopy(records[('ent-demo-model',1)]);r['id']='ent-demo-copy';r['canonical_name']='Ｄｅｍｏ-１'
    with pytest.raises(ContractError,match='ambiguous entity name'):guard_ai_lexicon(records,{key(r):r})


def test_prepare_exports_full_index(tmp_path,records):
    p=tmp_path/'store';p.mkdir()
    from observatory.store import record_path
    for r in records.values():write_json(p/record_path(r),r)
    m,w=prepare(p,'demo','daily',DAY,DAY,DAY,tmp_path/'req')
    assert read_json(tmp_path/'req'/'lexicon-index.json')['counts']['entities']==1
    assert (tmp_path/'req'/'observation-plan.json').exists()
    assert (tmp_path/'req'/'lexicon-delta.json').exists()
    assert 'config/lexicon.json' in {x['path'] for x in m['config_files']}


def test_duplicate_candidate_and_finalization_blocked(records):
    old=records[('can-demo-unresolved',1)]
    r=deepcopy(old);r['id']='can-demo-copy';r['raw_term']='Ｄｅｍｏ　Ｃｏｎｔｒｏｌ'
    with pytest.raises(ContractError,match='duplicate candidate'):guard_ai_lexicon(records,{key(r):r})
    r=deepcopy(old);r['revision']=2;r['status']='resolved';r['resolved_to']={'id':'ent-demo-model','revision':1}
    with pytest.raises(ContractError,match='finalization'):guard_ai_lexicon(records,{key(r):r})


def test_duplicate_relation_blocked(records):
    r=deepcopy(records[('ent-demo-model',1)]);r['id']='ent-demo-other';r['canonical_name']='Other';r['aliases']=[]
    records[key(r)]=r
    relation={'schema_version':'1.0','id':'rel-demo-first','revision':1,'classification':'demo','title':'Demo relationship','type':'relation','status':'verified','recorded_at':TIME,
              'subject':{'id':'ent-demo-model','revision':1},'object':{'id':'ent-demo-other','revision':1},'relation_type':'related_to','effective_from':None,'effective_until':None,
              'evidence':deepcopy(r['evidence'])}
    records[key(relation)]=relation
    other=deepcopy(relation);other['id']='rel-demo-copy'
    with pytest.raises(ContractError,match='duplicate relation'):guard_ai_lexicon(records,{key(other):other})


def test_established_rotation_covers_pool(records):
    e=records[('ent-demo-model',1)]
    for n in range(45):
        other=deepcopy(e);other.update(id=f'ent-demo-model-{n}',canonical_name=f'Demo model {n}',aliases=[])
        records[key(other)]=other
    cfg=read_json(ROOT/'config/lexicon.json');obs=read_json(ROOT/'config/observation.json')
    seen=set()
    for day in ['2026-12-01','2026-12-02','2026-12-03']:
        plan=observation_plan(LexiconIndex(records,day),day,cfg,obs)
        assert len(plan['queries'])==30
        seen.update(q['entity_ref']['id'] for q in plan['queries'] if q['lane']=='established')
    assert len(seen)==46
