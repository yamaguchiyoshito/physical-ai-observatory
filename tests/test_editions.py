from copy import deepcopy
import pytest
from observatory.editions import edition_contracts, edition_metrics, validate_edition, validate_edition_group
from observatory.store import ContractError, ROOT, read_json


def product(profile):
    spec=edition_contracts()['profiles'][profile]
    return {'id':'prd-test-'+profile,'profile':profile,
            'figure_refs':[{'id':'fig-test-x','revision':1}]*spec['min_figures'],
            'sections':[{'heading':s['heading'],'blocks':[
                {'kind':k,'text':f'{profile} {s["heading"]} {k}', 'refs':[{'id':'clm-test-x','revision':1}]}
                for k in s['required_kinds']]} for s in spec['sections']]}


@pytest.mark.parametrize('profile',list(edition_contracts()['profiles']))
def test_full_profile(profile):
    assert validate_edition(product(profile))=='full'


def test_order_and_required_kind():
    p=product('research');p['sections'].reverse()
    with pytest.raises(ContractError,match='headings'):validate_edition(p)
    p=product('research');p['sections'][1]['blocks'][0]['kind']='context'
    with pytest.raises(ContractError,match='block kind'):validate_edition(p)


def test_limits_and_evidence():
    p=product('brief');p['sections'][0]['blocks'][0]['text']='長'*601
    with pytest.raises(ContractError,match='character budget'):validate_edition(p)
    p=product('academy');p['figure_refs']=[]
    with pytest.raises(ContractError,match='figure budget'):validate_edition(p)
    p=product('business');p['sections'][-1]['blocks'][0]['refs']=[]
    with pytest.raises(ContractError,match='action must'):validate_edition(p)


def test_limited_mode():
    p=product('brief');p['sections']=[{'heading':edition_contracts()['limited_heading'], 'blocks':[{'kind':'context','text':'対象期間を調査したが重要な新着は未確認。','refs':[]}]}]
    assert validate_edition(p)=='limited-evidence'
    p['figure_refs']=[{'id':'fig-test-x','revision':1}]
    with pytest.raises(ContractError,match='context only'):validate_edition(p)


def test_scheduled_and_regenerate_coverage():
    for name in ('daily','weekly','monthly','regenerate'):
        assert set(read_json(ROOT/'pipelines'/f'{name}.json')['profiles'])<=set(edition_contracts()['profiles'])
    report=validate_edition_group([product(p) for p in ['brief','academy','research','executive','business']])
    assert len(report)==5 and all(x['mode']=='full' and x['claim_refs'] for x in report)
