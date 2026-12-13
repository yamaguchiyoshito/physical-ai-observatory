from copy import deepcopy
from pathlib import Path
import pytest

from observatory.bizdev import (DEMO, DEMO_PLAN, inspect, effective_policies,
                                policy_changes, run, snapshot, demo_core)
from observatory.store import CORE, ROOT, ContractError, read_store, read_json, ref, key, digest, validate_store

DAY='2026-12-13'

@pytest.fixture(scope='module')
def inputs():
    return demo_core(read_store(CORE)),read_store(DEMO),read_json(DEMO_PLAN)


def result(inputs, **kw):
    c,o,p=inputs
    return inspect(c,o,as_of=DAY,plans=p,**kw)


def dossier(report,id):
    return next(x for x in report['dossiers'] if x['ref']['id']==id)


def test_fixture_review_read_only(inputs):
    c,o,p=inputs;before=(digest(c),digest(o));r=result(inputs,previous='2026-12-12')
    assert (digest(c),digest(o))==before
    assert r['counts']['core_records']==len(snapshot(c,DAY))
    assert r['counts']['overlay_records']==17
    assert r['counts']['opportunities']==2
    assert r['counts']['connection_hypotheses']==3
    assert r['counts']['confirmed_demands_recorded']==1
    assert r['counts']['confirmed_capabilities_recorded']==1
    assert all(d['phase_transition'] is None and d['review_state']=='human-review-required' for d in r['dossiers'])
    assert all(x['state']=='connection-hypothesis' for x in r['matches'])
    assert dossier(r,'opp-demo-regression')['public_sources']


def test_window_condition_not_proof_of_demand(inputs):
    r=result(inputs);a=dossier(r,'opp-demo-regression')['windows'][0]
    assert a['recorded_status']=='monitoring' and a['review_state']=='not-open'
    cond=next(x for x in a['conditions'] if x['name']=='技術の可能性')
    assert cond['recorded_state']=='met' and cond['review_state']=='review-required'
    b=dossier(r,'opp-demo-simulation')['windows'][0]
    assert b['review_state']=='recorded-open-conditions-met'


def test_recorded_open_without_local_support_not_eligible(inputs):
    c,o,p=deepcopy(inputs);w=o['win-demo-simulation',1];w['conditions'][0]['refs']=[{'id':'ent-world-model','revision':1}]
    r=inspect(c,o,as_of=DAY,plans=p);w=dossier(r,'opp-demo-simulation')['windows'][0]
    assert w['recorded_status']=='open' and w['review_state']=='review-required'


def test_window_expiration(inputs):
    c,o,p=inputs;r=inspect(c,o,as_of='2026-12-21',plans=p)
    w=dossier(r,'opp-demo-simulation')['windows'][0]
    assert not w['within_recorded_dates'] and w['review_state']=='review-required'


def test_stale_core_ref_blocks_recorded_open(inputs):
    c,o,p=deepcopy(inputs);e=deepcopy(c['ent-world-model',1]);e['revision']=2;e['recorded_at']=DAY+'T15:00:00+09:00';c[key(e)]=e
    # The stakeholder plan still references a formerly approved decision. It is
    # now stale through the opportunity's transitive dependencies.
    with pytest.raises(ContractError,match='stakeholder confirmation'):
        inspect(c,o,as_of=DAY,plans=p)
    r=inspect(c,o,as_of=DAY)
    d=dossier(r,'opp-demo-simulation');assert d['windows'][0]['review_state']=='review-required'
    assert any(x['reason']=='stale-reference' and x['id']=='ent-world-model' for x in d['issues'])


def test_policy_diff_and_stale_policy_reference(inputs):
    r=result(inputs,previous='2026-12-12');x=r['policy_changes'][0]
    assert x['change']=='revised' and x['focus_added']==['データ来歴']
    assert x['constraints_added']==['変更来歴の保存']
    d=dossier(r,'opp-demo-regression')
    assert {'reason':'inactive-policy','id':'pol-demo-bizdev-priority','revision':1} in d['issues']
    assert d['policy_review'][0]['scope']=='explicit-reference'


def test_policy_future_proposal_expiry_and_retirement(inputs):
    _,o,_=deepcopy(inputs);p=o['pol-demo-bizdev-priority',2];pid=p['id']
    future=dict(p,revision=3,effective_from='2027-01-01',status='approved')
    o[key(future)]=future
    assert effective_policies(o,DAY)[pid]['revision']==2
    assert effective_policies(o,'2027-01-01')[pid]['revision']==3
    proposal=dict(future,revision=4,status='proposed',effective_from=DAY);o[key(proposal)]=proposal
    assert effective_policies(o,DAY)[pid]['revision']==2
    retire=dict(future,revision=5,status='retired',effective_from='2027-01-02');o[key(retire)]=retire
    assert pid not in effective_policies(o,'2027-01-02')
    assert policy_changes(o,'2027-01-01','2027-01-02')[0]['change']=='deactivated'
    o[key(future)]['effective_until']='2027-01-01';o.pop(key(retire));assert pid not in effective_policies(o,'2027-01-02')


def test_capital_records_not_financial_amount_and_validation_not_success(inputs):
    r=result(inputs);assert r['capital_status_counts']==[
        {'stage':'startup','status':'acquired','records':1},
        {'stage':'startup','status':'expected','records':1},
        {'stage':'sustaining','status':'expected','records':1}]
    d=dossier(r,'opp-demo-simulation');assert d['validations'][0]['status']=='completed'
    assert '未達' in d['validations'][0]['result']
    assert d['phase']=='validation' and d['phase_transition'] is None


def test_stakeholder_record_requires_evidence(inputs):
    c,o,p=deepcopy(inputs);field=p['opportunities'][0]['roles']['decision-maker'];field['refs']=[{'id':'ent-world-model','revision':1}]
    with pytest.raises(ContractError,match='stakeholder confirmation'):
        inspect(c,o,as_of=DAY,plans=p)


def test_roles_default_unknown_and_not_all_confirmed(inputs):
    r=result(inputs);d=dossier(r,'opp-demo-simulation')
    assert len(d['roles'])==6 and len(d['ownership'])==7
    assert d['roles']['decision-maker']['state']=='confirmed'
    assert d['roles']['champion']['state']=='unknown'
    assert d['ownership']['operation']['state']=='proposed'
    assert dossier(r,'opp-demo-regression')['roles']['economic-buyer']['state']=='unknown'


def test_sidecar_rejects_stale_opportunity_and_restricted_reference(inputs):
    c,o,p=deepcopy(inputs);r=deepcopy(o['opp-demo-simulation',1]);r['revision']=2;o[key(r)]=r
    with pytest.raises(ContractError,match='current opportunity'):
        inspect(c,o,as_of=DAY,plans=p)
    c,o,p=deepcopy(inputs);o['dec-demo-simulation',1]['classification']='restricted'
    with pytest.raises(ContractError,match='restricted reference'):
        inspect(c,o,as_of=DAY,plans=p)


def test_separate_store_and_output_guards(tmp_path):
    args=dict(core=CORE,overlay=DEMO,plans_path=DEMO_PLAN,as_of=DAY,previous='2026-12-12')
    with pytest.raises(ContractError,match='outside this repository'):
        run(**args,out=tmp_path/'real',local=True)
    with pytest.raises(ContractError,match='exactly one'):
        run(**args,out=tmp_path/'missing')
    with pytest.raises(ContractError,match='disjoint'):
        run(**args,out=DEMO/'generated',demo=True)
    result=run(**args,out=tmp_path/'demo',demo=True)
    assert result['status']=='review-only'
    assert (tmp_path/'demo/portfolio.json').exists()
    assert len(list((tmp_path/'demo/dossiers').glob('*.md')))==2
    assert len(list((tmp_path/'demo/decision-briefs').glob('*.md')))==2
    assert len(list((tmp_path/'demo/champion-kits').glob('*.md')))==2
    assert len(list((tmp_path/'demo/governance-briefs').glob('*.md')))==2
    assert len(list((tmp_path/'demo/partner-briefs').glob('*.md')))==2
    assert '架空の組織データ' in (tmp_path/'demo/portfolio.md').read_text()
    with pytest.raises(ContractError,match='new output directory'):
        run(**args,out=tmp_path/'demo',demo=True)
    with pytest.raises(ContractError,match='classification'):
        validate_store(read_store(DEMO),'core')


def test_future_demand_not_confirmed_or_matched(inputs):
    c,o,p=deepcopy(inputs)
    o['dem-demo-simulation',1]['observed_on']='2026-12-14'
    r=inspect(c,o,as_of=DAY)
    assert r['counts']['confirmed_demands_recorded']==0
    assert all(m['demand_ref']['id']!='dem-demo-simulation' for m in r['matches'])
    assert dossier(r,'opp-demo-simulation')['windows'][0]['review_state']=='review-required'


def test_config_fingerprint_and_no_internal_core_mutation(inputs):
    c,o,p=inputs
    r=result(inputs)
    assert len(r['review_config_digest'])==64 and len(r['stakeholder_contract_digest'])==64
    assert r['core_snapshot_digest']==digest(snapshot(c,DAY))
    assert all(v['classification']=='public' for v in c.values())


def test_demo_core_pinned_against_growth(inputs):
    c,_,_=deepcopy(inputs);original=digest(c);e=deepcopy(c['ent-world-model',1]);e['revision']=2;e['recorded_at']='2026-12-14T12:00:00+09:00';c[key(e)]=e
    assert digest(demo_core(c))==original
    c['ent-world-model',1]['title']='altered'
    with pytest.raises(ContractError,match='snapshot mismatch'):
        demo_core(c)
