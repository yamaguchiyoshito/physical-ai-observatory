"""Compact, deterministic connector catalogue. Not the source of truth."""
from __future__ import annotations
import argparse
from collections import defaultdict
from pathlib import Path
from .store import CORE, ROOT, digest, latest, read_store, validate_store, write_json, read_json, ContractError, ref
from .lexicon import observed_day, LexiconIndex, observation_plan

PAGE_SIZE = 60


def catalog_documents(records):
    current=latest(records)
    by_type=defaultdict(list)
    for r in sorted(current.values(), key=lambda r:(r['type'],r['id'])):
        item=ref(r)|{'title':r['title'],'status':r['status']}
        fields={'source':('url','publisher','published_on'), 'entity':('canonical_name','entity_type','aliases','name_ja','identity_uris'),
                'event':('event_key','occurred_on','published_on','entity_refs','claim_refs'),
                'candidate':('raw_term','proposed_type','possible_matches'),
                'relation':('subject','object','relation_type'), 'product':('period','profile'),
                'claim':('claim_kind',)}.get(r['type'],())
        item.update({k:r[k] for k in fields if k in r})
        by_type[r['type']].append(item)
    docs={}; index={}
    for typ, rows in sorted(by_type.items()):
        pages=[]
        for i in range(0,len(rows),PAGE_SIZE):
            name=f'{typ}-{i//PAGE_SIZE+1:03d}.json'
            docs[name]=rows[i:i+PAGE_SIZE];pages.append(name)
        index[typ]={'count':len(rows),'pages':pages}
    as_of=max((observed_day(r) for r in current.values()),default=None)
    if as_of:
        lex=LexiconIndex(records,as_of)
        docs['observation-plan.json']=observation_plan(lex,as_of,read_json(ROOT/'config/lexicon.json'),read_json(ROOT/'config/observation.json'))
    docs['index.json']={'schema_version':'1.0','snapshot_digest':digest(records),'records':len(records),'as_of':as_of,
                        'types':index,'note':'派生索引。根拠・定義・版の正本はdata/core。観測計画はas_of時点の参考であり検索実績ではない。'}
    return docs


def build_catalog(store=CORE,out=ROOT/'catalog',check=False):
    records=read_store(store);validate_store(records,'core');docs=catalog_documents(records)
    existing={p.name:p for p in out.glob('*.json')}
    if check:
        if set(existing)!=set(docs) or any(read_json(existing[n])!=v for n,v in docs.items()):
            raise ContractError('connector catalog is stale: rebuild with python -m observatory.catalog')
    else:
        for n,v in docs.items():write_json(out/n,v)
        for n,p in existing.items():
            if n not in docs:p.unlink()
    return {'records':len(records),'pages':len(docs)}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    print(build_catalog(check=a.check))
