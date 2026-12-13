from copy import deepcopy
from datetime import date
from pathlib import Path
import subprocess

import pytest
from observatory import intake
from observatory.store import ContractError, read_json, read_store, write_json
from scripts.github_intake import allowed_submission
from test_intake import packet, BASE, TODAY


def batch():
    children=[]
    for day in ('2026-11-01','2026-11-03'):
        p=packet('daily-backfill')
        p['period']={'start':day,'end':day}
        for r in p['records']:
            r['id']=r['id']+'-'+day.replace('-','')
            r['period']=deepcopy(p['period'])
        children.append(p)
    return {'schema_version':'1.0','base_commit':BASE,'period_type':'daily-backfill-batch',
            'period':{'start':'2026-11-01','end':'2026-11-03'},
            'as_of':TODAY.isoformat(),'packets':children,'notes':'isolated fixture'}


def run_batch(tmp_path, monkeypatch, p):
    monkeypatch.setattr(intake,'git_head',lambda:BASE)
    monkeypatch.setattr('observatory.production.git_head',lambda:BASE)
    root=tmp_path/'repo';root.mkdir()
    store=root/'data/core';store.mkdir(parents=True)
    runs=root/'runs'
    input_file=tmp_path/'submission.json';write_json(input_file,p)
    return root, store, runs, input_file


def test_batch_materializes_two_days_with_separate_receipts(tmp_path,monkeypatch):
    p=batch()
    first=p['packets'][0]['records'][0]
    p['packets'][1]['records'][0]['sections'][0]['blocks'][0]['refs']=[{'id':first['id'],'revision':1}]
    root,store,runs,f=run_batch(tmp_path,monkeypatch,p)
    result=intake.materialize(f,expected_base=BASE,store=store,runs=runs,root=root,today=TODAY)
    assert result['days']==['2026-11-01','2026-11-03']
    assert result['added']==4 and len(set(result['run_ids']))==2
    assert len(read_store(store))==4
    assert intake.check_intakes(root,store,runs)=={'intakes':2,'batches':1}
    receipt=read_json(root/result['batch_receipt_path'])
    assert receipt['publication']=='not-published'
    assert [x['run_id'] for x in receipt['children']]==result['run_ids']
    for child,run_id in zip(p['packets'],result['run_ids']):
        manifest=read_json(runs/run_id/'manifest.json')
        assert manifest['period']==child['period']
        assert manifest['git_commit']==BASE
        assert manifest['as_of']==p['as_of']
        assert read_json(runs/run_id/'receipt.json')['publication']=='not-published'
    tampered=deepcopy(p);tampered['notes']='changed'
    write_json(root/result['packet_path'],tampered)
    with pytest.raises(ContractError,match='batch receipt missing or altered'):
        intake.check_intakes(root,store,runs)


def test_batch_second_child_failure_has_no_live_writes(tmp_path,monkeypatch):
    p=batch()
    p['packets'][1]['records'][0]['sections'][0]['blocks'][0]['refs']=[{'id':'clm-missing','revision':1}]
    root,store,runs,f=run_batch(tmp_path,monkeypatch,p)
    with pytest.raises(ContractError,match='unresolved reference'):
        intake.materialize(f,expected_base=BASE,store=store,runs=runs,root=root,today=TODAY)
    assert read_store(store)=={}
    assert not list(runs.rglob('*.json'))
    assert not list((root/'intake').rglob('*.json'))
    assert not list((root/'intake-batch-receipts').rglob('*.json'))
    assert not (store/'.ingest.lock').exists()


def test_batch_rejects_date_order_duplicate_and_mismatched_span():
    p=batch();p['packets'].reverse()
    with pytest.raises(ContractError,match='ascending order'):
        intake.validate_batch(p,BASE,TODAY)
    p=batch();p['packets'][1]['period']=deepcopy(p['packets'][0]['period'])
    for r in p['packets'][1]['records']:
        r['period']=deepcopy(p['packets'][1]['period'])
    with pytest.raises(ContractError,match='ascending order'):
        intake.validate_batch(p,BASE,TODAY)
    p=batch();p['period']['start']='2026-11-02'
    with pytest.raises(ContractError,match='first and last'):
        intake.validate_batch(p,BASE,TODAY)


def test_batch_rejects_cross_child_duplicate_and_stale_base(monkeypatch):
    p=batch();p['packets'][1]['records'][0]['id']=p['packets'][0]['records'][0]['id']
    with pytest.raises(ContractError,match='duplicate record across'):
        intake.validate_batch(p,BASE,TODAY)
    with pytest.raises(ContractError,match='stale batch base'):
        intake.validate_batch(batch(),'b'*40,TODAY)
    p=batch();p['packets'][1]['base_commit']='b'*40
    with pytest.raises(ContractError,match='stale intake base'):
        intake.validate_batch(p,BASE,TODAY)
    monkeypatch.setattr(intake,'MAX_BATCH_RECORDS',3)
    with pytest.raises(ContractError,match='total record limit'):
        intake.validate_batch(batch(),BASE,TODAY)


def test_batch_raw_packet_and_git_guard(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    def git(*args):
        return subprocess.check_output(['git',*args],text=True).strip()
    git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid')
    Path('trusted.py').write_text('pass\n');git('add','.');git('commit','-qm','base')
    base=git('rev-parse','HEAD')
    p=batch();p['base_commit']=base
    for child in p['packets']:
        child['base_commit']=base
    path=intake.packet_path(p);write_json(path,p)
    git('add','.');git('commit','-qm','batch')
    assert allowed_submission(base,git('rev-parse','HEAD'),intake.branch_name(p))==path.as_posix()
    store=tmp_path/'data';store.mkdir()
    with pytest.raises(ContractError,match='batch child packet missing or altered'):
        intake.check_intakes(tmp_path,store,tmp_path/'runs')
    Path('trusted.py').write_text('raise Exception()\n')
    git('add','.');git('commit','-qm','bad')
    with pytest.raises(ContractError,match='exactly one packet'):
        allowed_submission(base,git('rev-parse','HEAD'),intake.branch_name(p))
