"""Deterministic editorial contracts, separate from evidence and semantic review."""
from __future__ import annotations
from collections import defaultdict
from .store import ROOT, ContractError, read_json


def edition_contracts():
    return read_json(ROOT / 'config/edition-contracts.json')


def edition_metrics(product):
    blocks = [b for s in product['sections'] for b in s['blocks']]
    return {'body_characters':sum(len(b['text']) for b in blocks),
            'sections':len(product['sections']), 'figures':len(product['figure_refs']),
            'claim_refs':len({(x['id'],x['revision']) for b in blocks if b['kind']=='fact' for x in b['refs']})}


def validate_edition(product, contracts=None):
    contracts = contracts or edition_contracts()
    spec = contracts['profiles'].get(product['profile'])
    if spec is None:
        return 'legacy-profile'
    def fail(message):
        raise ContractError(f'{product["id"]}: edition contract: {message}')
    sections = product['sections']
    if len(sections)==1 and sections[0]['heading']==contracts['limited_heading']:
        # Explicit escape hatch for genuinely insufficient evidence. Never fabricate facts or figures.
        if (product['figure_refs'] or any(b['kind']!='context' or not b['text'].strip() for b in sections[0]['blocks'])):
            fail('limited-evidence edition must contain context only, without figures')
        if edition_metrics(product)['body_characters']>spec['max_body_characters']:
            fail('limited-evidence edition exceeds reading budget')
        return 'limited-evidence'
    if [s['heading'] for s in sections] != [s['heading'] for s in spec['sections']]:
        fail('required ordered section headings differ from profile')
    for section, required in zip(sections,spec['sections']):
        kinds = {b['kind'] for b in section['blocks']}
        if not set(required['required_kinds']) <= kinds:
            fail('required block kind missing in '+section['heading'])
        for b in section['blocks']:
            if not b['text'].strip():fail('empty prose')
            if b['kind']=='action' and not b['refs']:fail('action must identify its evidence or hypothesis')
    metrics=edition_metrics(product)
    if metrics['body_characters']>spec['max_body_characters']:
        fail('body character budget exceeded')
    if not spec['min_figures']<=metrics['figures']<=spec['max_figures']:
        fail('figure budget violated')
    if not metrics['claim_refs']:
        fail('full edition needs verified claim references')
    return 'full'


def validate_edition_group(products, contracts=None):
    """Validate new editions only; immutable historical products are not retroactively rewritten."""
    contracts=contracts or edition_contracts()
    seen=defaultdict(set)
    report=[]
    for p in products:
        mode=validate_edition(p,contracts)
        if mode=='full':
            # Prevent trivial re-labeling of one entire text across roles; semantic quality needs human review.
            prose=''.join(''.join(b['text'].split()) for s in p['sections'] for b in s['blocks'])
            if seen[prose]-{p['profile']}:
                raise ContractError('identical body across different edition profiles')
            seen[prose].add(p['profile'])
        report.append({'id':p['id'],'profile':p['profile'],'mode':mode,**edition_metrics(p)})
    return report
