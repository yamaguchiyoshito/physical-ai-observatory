from copy import deepcopy
from datetime import date
from pathlib import Path
import subprocess

import pytest
from observatory import intake
from observatory.catalog import build_catalog
from observatory.store import (ContractError, read_json, read_store, write_json,
                               validate_store, ROOT, CORE)
from scripts.github_intake import allowed_submission
from scripts.prepare_scheduled import period_dates

BASE='a'*40
TODAY=date(2026,12,13)


def packet(period='daily'):
    start,end,as_of=period_dates(period,TODAY)
    profiles=read_json(ROOT/'pipelines'/f'{period}.json')['profiles']
    return {'schema_version':'1.0','base_commit':BASE,'period_type':period,
            'period':{'start':start,'end':end},'as_of':as_of,'model':'test-fixture',
            'notes':'架空のテスト。公開しない。','records':[
                {'schema_version':'1.0','id':f'prd-intake-{period}-{profile}',
                 'revision':1,'recorded_at':as_of+'T09:00:00+09:00','classification':'public',
                 'title':'候補取り込み動作試験','type':'product','status':'draft','profile':profile,
                 'period':{'start':start,'end':end},'manifest_id':intake.PLACEHOLDER,'model':'test-fixture',
                 'sections':[{'heading':'観測範囲と根拠の不足','blocks':[{'kind':'context','text':'テストデータ。実ニュースではない。','refs':[]}]}],
                 'figure_refs':[]} for profile in profiles]}


@pytest.mark.parametrize('period', ['daily','weekly','monthly'])
def test_materialize_profiles(tmp_path,monkeypatch,period):
    monkeypatch.setattr(intake,'git_head',lambda:BASE)
    monkeypatch.setattr('observatory.production.git_head',lambda:BASE)
    store=tmp_path/'data';store.mkdir();runs=tmp_path/'runs';p=packet(period)
    file=tmp_path/intake.packet_path(p);write_json(file,p)
    r=intake.materialize(file,expected_base=BASE,store=store,runs=runs,today=TODAY)
    assert r['added']==len(p['records'])
    assert intake.check_intakes(tmp_path,store,runs)=={'intakes':1}
    assert validate_store(read_store(store),'core')==[]
    receipt=read_json(runs/r['run_id']/'receipt.json')
    assert receipt['publication']=='not-published'
    assert all(x['manifest_id']==r['run_id'] and x['status']=='draft' for x in read_store(store).values())
    assert intake.PLACEHOLDER!=r['run_id']
    p['notes']='altered';write_json(file,p)
    with pytest.raises(ContractError,match='hash/path mismatch'):
        intake.check_intakes(tmp_path,store,runs)


def test_stale_base():
    with pytest.raises(ContractError,match='stale intake base'):
        intake.validate_packet(packet(),'b'*40,TODAY)


def test_reject_internal_and_approved():
    p=packet();p['records'][0]['classification']='internal'
    with pytest.raises(ContractError,match='only public-source'):
        intake.validate_packet(p,BASE,TODAY)
    p=packet();p['records'][0]['status']='approved'
    with pytest.raises(ContractError,match='unapproved packet draft'):
        intake.validate_packet(p,BASE,TODAY)


def test_reject_profile_omission_and_period():
    p=packet();p['records'].pop()
    with pytest.raises(ContractError,match='one draft per configured profile'):
        intake.validate_packet(p,BASE,TODAY)
    p=packet();p['period']['start']='2026-12-01'
    with pytest.raises(ContractError,match='completed JST'):
        intake.validate_packet(p,BASE,TODAY)


def test_reject_unmaterialized(tmp_path):
    store=tmp_path/'data';store.mkdir();p=packet();write_json(tmp_path/intake.packet_path(p),p)
    with pytest.raises(ContractError,match='unmaterialized intake'):
        intake.check_intakes(tmp_path,store,tmp_path/'runs')


def test_catalog_real_data(tmp_path):
    r=build_catalog(CORE,tmp_path)
    assert r['records']==len(read_store(CORE)) and build_catalog(CORE,tmp_path,check=True)==r
    (tmp_path/'index.json').write_text('{}')
    with pytest.raises(ContractError,match='catalog is stale'):
        build_catalog(CORE,tmp_path,check=True)


def test_data_only_git_guard(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
    git('init','-q');git('config','user.name','test');git('config','user.email','test@example.invalid')
    Path('trusted.py').write_text('pass\n');git('add','.');git('commit','-qm','base');base=git('rev-parse','HEAD')
    p=packet();p['base_commit']=base;path=intake.packet_path(p);write_json(path,p)
    git('add','.');git('commit','-qm','packet');head=git('rev-parse','HEAD')
    assert allowed_submission(base,head,intake.branch_name(p))==path.as_posix()
    Path('trusted.py').write_text('raise Exception()\n');git('add','.');git('commit','-qm','invalid')
    with pytest.raises(ContractError,match='exactly one packet'):
        allowed_submission(base,git('rev-parse','HEAD'),intake.branch_name(p))
