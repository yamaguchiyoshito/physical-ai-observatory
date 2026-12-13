"""Deterministic, read-only vocabulary resolution and observation planning.

Semantic extraction and evidence verification are AI/reviewer responsibilities.
No network, auto-merge, or mutation of the canonical store occurs here.
"""
from __future__ import annotations

import math
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .store import (ROOT, JST, ContractError, canonical, sha, read_json,
                    write_json, validate_schema, validate_record, validate_store, schema, key,
                    ref, latest, digest)

ACTIVE = {'verified', 'established'}
ENTITY_TYPES = {'organization', 'person', 'technology', 'concept', 'model',
                'product', 'dataset', 'benchmark', 'standard', 'industry', 'use-case'}
LANES = ('established', 'strategy', 'exploration')


def normalize_name(value: str) -> str:
    # Retain punctuation and diacritics: version numbers and technical names matter.
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def normalize_uri(value: str) -> str:
    p = urlsplit(value)
    # Same identity rule as store.py. Do not equate distinct paths or query strings.
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip('/'), p.query, ''))


def observed_day(record):
    return datetime.fromisoformat(record['recorded_at'].replace('Z', '+00:00')).astimezone(JST).date().isoformat()


def _names(r):
    return [r['canonical_name'], *r['aliases'], *([r['name_ja']] if r.get('name_ja') else [])]


def _as_of_records(records, as_of):
    date.fromisoformat(as_of)
    return {k: r for k, r in records.items() if observed_day(r) <= as_of}


class LexiconIndex:
    def __init__(self, records, as_of):
        self.records = _as_of_records(records, as_of)
        self.current = latest(self.records)
        self.entities = {r['id']: r for r in self.current.values() if r['type'] == 'entity'}
        self.candidates = {r['id']: r for r in self.current.values() if r['type'] == 'candidate'}
        self.relations = {r['id']: r for r in self.current.values() if r['type'] == 'relation'}
        self.name_map = defaultdict(set)
        self.uri_map = defaultdict(set)
        for r in self.entities.values():
            for name in _names(r):
                if normalize_name(name): self.name_map[normalize_name(name)].add(r['id'])
            for uri in r['identity_uris']:
                self.uri_map[normalize_uri(uri)].add(r['id'])
        self.candidate_map = defaultdict(list)
        for r in self.candidates.values():
            self.candidate_map[(r['proposed_type'], normalize_name(r['raw_term']))].append(r['id'])

    def lookup(self, term, proposed_type=None, identity_uri=None):
        names = self.name_map.get(normalize_name(term), set())
        uris = self.uri_map.get(normalize_uri(identity_uri), set()) if identity_uri else set()
        matches = sorted(names | uris)
        eligible = [i for i in matches if self.entities[i]['status'] in ACTIVE and
                    (not proposed_type or self.entities[i]['entity_type'] == proposed_type)]
        # URI match can identify an active record only if name/type provide no contradictory evidence.
        # Even this is a suggestion, not authority to alter the canonical record.
        if (len(uris) == 1 and len(eligible) == 1 and eligible[0] in uris and
                (not names or names == uris)):
            outcome = 'identity-match'
        elif len(names) == 1 and len(eligible) == 1 and not identity_uri:
            outcome = 'name-match-review'
        elif matches:
            outcome = 'ambiguous-review'
        else:
            outcome = 'unrecognized'
        return {'term': term, 'proposed_type': proposed_type, 'identity_uri': identity_uri,
                'outcome': outcome,
                'matches': [ref(self.entities[i]) | {'status': self.entities[i]['status'],
                            'entity_type': self.entities[i]['entity_type'],
                            'match_basis': (['name'] if i in names else []) + (['identity-uri'] if i in uris else [])}
                            for i in matches],
                'review_required': outcome != 'identity-match'}

    def export(self, as_of):
        # Complete compact lookup index, separate from bounded AI context. No descriptions are invented.
        records = []
        for r in sorted(self.entities.values(), key=lambda r:r['id']):
            records.append(ref(r) | {k:r[k] for k in ('canonical_name','entity_type','status','aliases',
                            'definition','identity_uris','categories','first_observed_on','last_reviewed_on')} |
                           {'name_ja':r.get('name_ja'), 'source_refs': [e['source'] for e in r['evidence']]})
        return {'schema_version':'1.0','as_of':as_of,'snapshot_digest':digest(self.records),
                'entities': records,
                'relations': [ref(r) | {k:r[k] for k in ('subject','object','relation_type','status',
                                  'effective_from','effective_until')} | {'source_refs':[e['source'] for e in r['evidence']]}
                              for r in sorted(self.relations.values(),key=lambda r:r['id'])],
                'candidates': [ref(r) | {k:r[k] for k in ('raw_term','proposed_type','status','possible_matches')}
                               for r in sorted(self.candidates.values(),key=lambda r:r['id'])],
                'name_index': {k:sorted(v) for k,v in sorted(self.name_map.items())},
                'uri_index': {k:sorted(v) for k,v in sorted(self.uri_map.items())},
                'ambiguous_names': [{'normalized_name':k,'ids':sorted(v)} for k,v in sorted(self.name_map.items()) if len(v)>1],
                'counts': {'entities':len(records),'relations':len(self.relations),'candidates':len(self.candidates),
                           'active_entities':sum(r['status'] in ACTIVE for r in self.entities.values()),
                           'entity_types':dict(sorted(Counter(r['entity_type'] for r in self.entities.values()).items()))},
                'note':'名称一致は同一性の証明ではない。名称・関係は出典参照と版を確認する。'}


def propose_mentions(records, mode, mentions, as_of, recorded_at, staged_sources=None):
    """Return reviewable candidate records; repeated mentions do not silently create new identities."""
    if mode not in {'core','demo'}:
        raise ContractError('lexicon resolution requires core or demo mode')
    validate_store(records,mode)
    validate_schema(mentions,schema('lexicon-mentions'))
    when = datetime.fromisoformat(recorded_at.replace('Z','+00:00'))
    if when.tzinfo is None or when.astimezone(JST).date().isoformat() != as_of:
        raise ContractError('recorded_at must include timezone and fall on as-of JST day')
    base_digest=digest(records)
    staged={}
    if staged_sources is not None:
        if not isinstance(staged_sources,list) or len(staged_sources)>500:
            raise ContractError('staged sources must be an array of at most 500 records')
        for source in staged_sources:
            validate_record(source)
            if source['type']!='source' or source['status']!='verified':
                raise ContractError('staged sources must be verified source records')
            k=key(source)
            if k in staged or (k in records and records[k]!=source):
                raise ContractError('staged source identity conflict')
            staged[k]=source
    records=records|staged
    validate_store(records,mode)
    index = LexiconIndex(records,as_of)
    if set(records) != set(index.records):
        raise ContractError('resolution proposals require a current snapshot, not historical replay')
    results, groups = [], defaultdict(list)
    for m in mentions:
        term, typ = m['term'], m['proposed_type']
        if not normalize_name(term) or typ not in ENTITY_TYPES:
            raise ContractError('invalid term/type')
        for e in m['evidence']:
            target=index.records.get(key(e['source']))
            if not target or target['type']!='source' or target['status']!='verified':
                raise ContractError('mention evidence must reference a verified source revision')
        res=index.lookup(term,typ,m.get('identity_uri'))
        token=(typ,normalize_name(term))
        existing=index.candidate_map.get(token,[])
        if existing:
            res['existing_candidates']=[ref(index.candidates[i]) for i in sorted(existing)]
        results.append(res)
        if res['outcome'] in {'identity-match','name-match-review'}:
            # Known lexical matches are returned for resolution; no duplicate candidate or auto-merge.
            continue
        if existing and (len(existing)!=1 or index.candidates[existing[0]]['status']!='candidate'):
            res['outcome']='candidate-history-review'
            continue
        groups[token].append((m,res))
    proposals=[]
    for token, items in sorted(groups.items()):
        existing=index.candidate_map.get(token,[])
        prior=index.candidates[existing[0]] if existing else None
        ev={canonical(e):e for e in (prior['evidence'] if prior else [])}
        matches={key(x):x for x in (prior['possible_matches'] if prior else [])}
        for m,res in items:
            for e in m['evidence']:ev[canonical(e)]=e
            for x in res['matches']:matches[key(x)]={'id':x['id'],'revision':x['revision']}
        if len(ev)>100 or len(matches)>500:
            raise ContractError('candidate evidence/matches exceed contract; review manually')
        evidence=[ev[k] for k in sorted(ev)]
        refs=[matches[k] for k in sorted(matches)]
        if prior and set(ev)=={canonical(e) for e in prior['evidence']} and set(matches)=={key(x) for x in prior['possible_matches']}:
            for _,r in items:r['candidate_ref']=ref(prior);r['outcome']='existing-candidate'
            continue
        id_=prior['id'] if prior else 'can-lex-'+sha(canonical(list(token)))[:24]
        if not prior and id_ in index.current:
            raise ContractError('candidate identity collision; review manually')
        r=(dict(prior) if prior else {'schema_version':'1.0','id':id_,'classification':'public' if mode=='core' else 'demo',
             'type':'candidate','status':'candidate','title':items[0][0]['term'],'raw_term':items[0][0]['term'],
             'proposed_type':token[0],'context':items[0][0]['context']})
        r.update(revision=prior['revision']+1 if prior else 1,recorded_at=recorded_at,
                 evidence=evidence,possible_matches=refs)
        proposals.append(r)
        for _,res in items:res['candidate_ref']=ref(r);res['outcome']='candidate-revision' if prior else 'new-candidate'
    combined=records|{key(r):r for r in proposals}
    warnings=validate_store(combined,mode)
    return {'schema_version':'1.0','as_of':as_of,'snapshot_digest':base_digest,
            'staged_source_refs':[ref(r) for r in sorted(staged.values(),key=key)],
            'resolutions':results,'proposed_records':proposals,'warnings':warnings,
            'note':'候補のみ。出典内容の意味確認・Entity確定・マージは別工程。正本は未変更。'}


def _rotate(items, count, day):
    if not items or count<=0:return []
    # Each daily batch visits successive contiguous slots (coverage does not depend on lexical priority).
    offset=day*count%len(items)
    return (items[offset:]+items[:offset])[:min(count,len(items))]


def allocate_budget(total, weights):
    if type(total) is not int or not 1<=total<=500 or any(type(weights[k]) is not int or weights[k]<0 for k in LANES):
        raise ContractError('invalid observation budget')
    if not sum(weights.values()):raise ContractError('no observation lane budget')
    raw={k:total*weights[k]/sum(weights.values()) for k in LANES}
    out={k:math.floor(v) for k,v in raw.items()}
    for k in sorted(LANES,key=lambda k:(-(raw[k]-out[k]),LANES.index(k)))[:total-sum(out.values())]:out[k]+=1
    return out


def observation_plan(index, as_of, config, observation):
    """Allocate query suggestions, not web calls or source access authorization."""
    budget=config['query_budget']
    weights=observation['budget_percent']
    if set(weights)!=set(LANES) or sum(weights.values())!=100:
        raise ContractError('observation weights must sum to 100')
    # Core and demo have no authorized internal strategy overlay. Redistribute proportionally.
    active_weights={**weights,'strategy':0}
    slots=allocate_budget(budget,active_weights)
    day=date.fromisoformat(as_of).toordinal()
    # No auto-fetch. Identity URLs are pointers; not an approved source registry.
    established=[]
    seen=set()
    for r in sorted(index.entities.values(),key=lambda r:r['id']):
        if r['status'] not in ACTIVE:continue
        name=r['canonical_name']
        # Avoid ambiguous term searches without disambiguation. Search text is treated as untrusted data.
        query=f'"{name.replace(chr(34), " ")}" physical AI robotics'
        n=normalize_name(query)
        if n not in seen:
            seen.add(n);established.append({'lane':'established','query':query,'entity_ref':ref(r),'reason':'rotating verified vocabulary'})
    candidates=[]
    for r in sorted(index.candidates.values(),key=lambda r:r['id']):
        if r['status']!='candidate':continue
        query=f'"{r["raw_term"].replace(chr(34), " ")}" robotics research official'
        n=normalize_name(query)
        if n not in seen:
            seen.add(n);candidates.append({'lane':'exploration','query':query,'candidate_ref':ref(r),'reason':'unresolved vocabulary'})
    topics=[]
    for q in config['open_queries']:
        n=normalize_name(q)
        if n not in seen:
            seen.add(n);topics.append({'lane':'exploration','query':q,'reason':'open discovery independent of existing vocabulary'})
    # Protect open discovery from an unbounded backlog of unresolved terms.
    exploration=slots['exploration']
    candidate_count=min(len(candidates),exploration//2)
    exploratory=_rotate(candidates,candidate_count,day)+_rotate(topics,exploration-candidate_count,day)
    queries=_rotate(established,slots['established'],day)+exploratory
    counts={k:sum(q['lane']==k for q in queries) for k in LANES}
    return {'schema_version':'1.0','as_of':as_of,'query_budget':budget,'configured_weights':weights,
            'effective_slots':slots,'actual_slots':counts,'unallocated_slots':budget-len(queries),
            'strategy_available':False,'queries':queries,'eligible_established':len(established),
            'eligible_candidates':len(candidates),'eligible_open_queries':len(topics),
            'note':'検索計画のみ。社内方針なしのため戦略枠を既知/探索へ比例再配分。URL自動巡回・外部送信なし。'}


def vocabulary_delta(index, start, end, as_of):
    if not date.fromisoformat(start)<=date.fromisoformat(end)<=date.fromisoformat(as_of):
        raise ContractError('invalid lexicon period')
    revisions=[ref(r)|{'type':r['type'],'status':r['status'],'recorded_on':observed_day(r)}
               for r in index.records.values() if r['type'] in {'entity','relation','candidate'} and start<=observed_day(r)<=end]
    revisions.sort(key=lambda r:(r['recorded_on'],r['id'],r['revision']))
    # Event period is not the discovery/recording date; never infer a term's historical first appearance.
    event_ids=defaultdict(set)
    events=[]
    for r in index.current.values():
        if r['type']!='event':continue
        basis=[k for k in ('occurred_on','published_on') if r[k] and start<=r[k]<=end]
        if not basis:continue
        events.append(ref(r)|{'date_basis':basis,'occurred_on':r['occurred_on'],'published_on':r['published_on']})
        for x in r['entity_refs']:event_ids[x['id']].add(r['id'])
    categories=Counter(c for r in index.entities.values() if r['status'] in ACTIVE for c in set(r['categories']))
    return {'schema_version':'1.0','period':{'start':start,'end':end},'as_of':as_of,
            'recorded_changes':revisions,
            'event_associations':[{'entity_id':i,'event_ids':sorted(v)} for i,v in sorted(event_ids.items())],
            'period_events':sorted(events,key=lambda r:r['id']),
            'category_counts':dict(sorted(categories.items())),
            'unclassified_entity_ids':sorted(r['id'] for r in index.entities.values() if r['status'] in ACTIVE and not r['categories']),
            'note':'記録日ベースの変更と、発表・出来事の期間関連を分離。後日の遡及観測を過去の語彙発見として数えない。分類の変更は人のレビュー対象。'}


def export_lexicon(records, mode, start, end, as_of, out: Path):
    if mode not in {'core','demo'}:raise ContractError('lexicon export requires core or demo mode')
    warnings=validate_store(records,mode)
    index=LexiconIndex(records,as_of)
    exported=index.export(as_of)
    plan=observation_plan(index,as_of,read_json(ROOT/'config/lexicon.json'),read_json(ROOT/'config/observation.json'))
    delta=vocabulary_delta(index,start,end,as_of)
    for name,obj in [('lexicon-index',exported),('observation-plan',plan),('lexicon-delta',delta)]:
        write_json(out/f'{name}.json',obj)
    return {'counts':exported['counts'],'query_slots':plan['actual_slots'],'query_budget':plan['query_budget'],
            'recorded_changes':len(delta['recorded_changes']),'period_events':len(delta['period_events']),
            'warnings':warnings}


def guard_ai_lexicon(current, candidates):
    """Block automatic semantic identity rewrites and new unresolved name collisions.

    Existing history is unchanged. Human-reviewed corrections can be staged via a
    separate PR and validated with the canonical store contract, not this AI ingest gate.
    """
    before=latest(current)
    after=latest(current|candidates)
    names=defaultdict(set)
    relation_ids=defaultdict(set)
    candidate_ids=defaultdict(set)
    def relation_key(r):
        return (r['subject']['id'],r['object']['id'],r['relation_type'],r['effective_from'],r['effective_until'])
    for r in after.values():
        if r['type']=='candidate':
            candidate_ids[(r['proposed_type'],normalize_name(r['raw_term']))].add(r['id'])
        if r['type']=='relation' and r['status']!='deprecated':
            relation_ids[relation_key(r)].add(r['id'])
        if r['type']=='entity' and r['status'] in ACTIVE:
            for n in _names(r):names[(r['entity_type'],normalize_name(n))].add(r['id'])
    # Check each proposed revision, not just the latest one (no hidden intermediate merge).
    for k,r in sorted(candidates.items()):
        if k in current:continue
        if r['type']=='candidate':
            if r['status']!='candidate':
                raise ContractError(f'{r["id"]}: candidate finalization requires human review')
            if candidate_ids[(r['proposed_type'],normalize_name(r['raw_term']))]-{r['id']}:
                raise ContractError(f'{r["id"]}: duplicate candidate; reuse existing identity')
            previous=current.get((r['id'],r['revision']-1)) or candidates.get((r['id'],r['revision']-1))
            if previous and (previous['status']!='candidate' or previous['proposed_type']!=r['proposed_type'] or
                             previous['raw_term']!=r['raw_term'] or
                             not {canonical(e) for e in previous['evidence']}<={canonical(e) for e in r['evidence']}):
                raise ContractError(f'{r["id"]}: candidate identity/history changes require human review')
        if r['type']=='relation' and r['status']!='deprecated' and relation_ids[relation_key(r)]-{r['id']}:
            raise ContractError(f'{r["id"]}: duplicate relation; update existing relation evidence instead')
        if r['type']!='entity':continue
        prior=before.get(r['id'])
        if r['revision']>1:
            prior=current.get((r['id'],r['revision']-1)) or candidates.get((r['id'],r['revision']-1))
        if prior:
            protected=('entity_type','canonical_name','definition','categories')
            if (any(prior[field]!=r[field] for field in protected) or
                prior.get('name_ja')!=r.get('name_ja') or
                not set(prior['aliases'])<=set(r['aliases']) or
                not set(prior['identity_uris'])<=set(r['identity_uris']) or
                (prior['status']!=r['status'] and r['status'] not in ACTIVE)):
                raise ContractError(f'{r["id"]}: semantic identity change requires separate human-reviewed PR')
        if r['status'] in {'merged','deprecated','rejected'}:
            raise ContractError(f'{r["id"]}: entity retirement or merge requires human review')
        if r['status'] not in ACTIVE:continue
        existing_names={normalize_name(n) for n in _names(prior)} if prior and prior['status'] in ACTIVE else set()
        for n in _names(r):
            normalized=normalize_name(n)
            if normalized not in existing_names and names[(r['entity_type'],normalized)]-{r['id']}:
                raise ContractError(f'{r["id"]}: ambiguous entity name; submit candidate instead')
