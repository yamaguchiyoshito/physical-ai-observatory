from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from .store import ROOT, CORE, JST, ContractError, read_store, validate_store, impacted, read_json, write_json
from .lexicon import export_lexicon, propose_mentions, LexiconIndex, ENTITY_TYPES
from .production import prepare, ingest
from .render import render
from .experience import build_experience


def main(argv=None):
    parser=argparse.ArgumentParser(prog='python -m observatory')
    sub=parser.add_subparsers(dest='command',required=True)
    def store_args(p):
        p.add_argument('--store',type=Path,default=CORE)
        p.add_argument('--mode',choices=['core','demo','overlay'],default='core')
    v=sub.add_parser('validate',help='validate schema and references');store_args(v)
    v.add_argument('--core-store',type=Path,help='optional public store references for overlay validation')
    p=sub.add_parser('prepare',help='generate manifest and AI request');store_args(p)
    p.add_argument('--period',choices=['daily','weekly','monthly','backfill','daily-backfill','policy-change','regenerate'],required=True)
    for opt in ('start','end','as-of'):p.add_argument('--'+opt,required=True)
    p.add_argument('--out',type=Path,required=True)
    i=sub.add_parser('ingest',help='validate and stage candidate bundle');store_args(i)
    i.add_argument('--manifest',type=Path,required=True);i.add_argument('--bundle',type=Path,required=True);i.add_argument('--runs',type=Path)
    r=sub.add_parser('render',help='build static site');store_args(r)
    r.add_argument('--out',type=Path,required=True);r.add_argument('--preview',action='store_true');r.add_argument('--png',action='store_true')
    x=sub.add_parser('experience',help='build offline knowledge explorer');store_args(x)
    x.add_argument('--out',type=Path,required=True);x.add_argument('--preview',action='store_true');x.add_argument('--png',action='store_true')
    a=sub.add_parser('impact',help='find reverse dependencies');store_args(a);a.add_argument('--id',required=True)
    l=sub.add_parser('lexicon',help='export complete vocabulary index, period changes and observation plan');store_args(l)
    for opt in ('start','end','as-of'):l.add_argument('--'+opt,required=True)
    l.add_argument('--out',type=Path,required=True)
    q=sub.add_parser('lexicon-resolve',help='propose candidates from evidence-backed lexical mentions');store_args(q)
    q.add_argument('--mentions',type=Path,required=True);q.add_argument('--as-of',required=True)
    q.add_argument('--staged-sources',type=Path,help='new verified source records in the same candidate bundle')
    q.add_argument('--recorded-at',help='timezone-aware timestamp on as-of JST day');q.add_argument('--out',type=Path,required=True)
    k=sub.add_parser('lexicon-lookup',help='look up existing IDs by name, alias or identity URI');store_args(k)
    k.add_argument('--term',required=True);k.add_argument('--type',choices=sorted(ENTITY_TYPES));k.add_argument('--uri')
    k.add_argument('--as-of',required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=='validate':
            records=read_store(args.store)
            pub=read_store(args.core_store) if args.core_store else None
            if pub is not None: validate_store(pub,'core')
            result={'records':len(records),'warnings':validate_store(records,args.mode,public_records=pub),'status':'ok'}
        elif args.command=='prepare':
            m,w=prepare(args.store,args.mode,args.period,args.start,args.end,args.as_of,args.out)
            result={'run_id':m['run_id'],'context_records':len(m['context_refs']),'context_truncated':m['context_truncated'],'warnings':w}
        elif args.command=='ingest':
            runs=args.runs or ((ROOT/'runs') if args.mode=='core' else args.store.parent/'runs')
            result=ingest(args.store,args.mode,args.manifest,args.bundle,runs)
        elif args.command=='lexicon-lookup':
            if args.mode not in {'core','demo'}:raise ContractError('lexicon lookup requires core or demo mode')
            records=read_store(args.store);validate_store(records,args.mode)
            result=LexiconIndex(records,args.as_of).lookup(args.term,args.type,args.uri)
        elif args.command in {'lexicon','lexicon-resolve'}:
            if args.out.resolve().is_relative_to(args.store.resolve()):
                raise ContractError('lexicon output must be outside record store')
            records=read_store(args.store)
            if args.command=='lexicon':
                result=export_lexicon(records,args.mode,args.start,args.end,args.as_of,args.out)
            else:
                result=propose_mentions(records,args.mode,read_json(args.mentions),args.as_of,
                                        args.recorded_at or datetime.now(JST).isoformat(),
                                        read_json(args.staged_sources) if args.staged_sources else None)
                write_json(args.out,result)
                result={'proposals':len(result['proposed_records']),'resolutions':len(result['resolutions']),
                        'out':str(args.out),'warnings':result['warnings']}
        elif args.command=='experience':
            result=build_experience(args.store,args.mode,args.out,preview=args.preview,png=args.png)
        elif args.command=='render':
            result=render(args.store,args.mode,args.out,preview=args.preview,png=args.png)
        else:
            records=read_store(args.store);validate_store(records,args.mode)
            result={'target':args.id,'impacted':impacted(records,args.id)}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ContractError,ValueError,OSError,KeyError,TypeError) as err:
        print(f'ERROR: {err}',file=sys.stderr)
        return 1

if __name__=='__main__':
    raise SystemExit(main())
