from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .store import ROOT, CORE, ContractError, read_store, validate_store, impacted
from .production import prepare, ingest
from .render import render


def main(argv=None):
    parser=argparse.ArgumentParser(prog='python -m observatory')
    sub=parser.add_subparsers(dest='command',required=True)
    def store_args(p):
        p.add_argument('--store',type=Path,default=CORE)
        p.add_argument('--mode',choices=['core','demo','overlay'],default='core')
    v=sub.add_parser('validate',help='validate schema and references');store_args(v)
    v.add_argument('--core-store',type=Path,help='optional public store references for overlay validation')
    p=sub.add_parser('prepare',help='generate manifest and AI request');store_args(p)
    p.add_argument('--period',choices=['daily','weekly','monthly','backfill','policy-change','regenerate'],required=True)
    for opt in ('start','end','as-of'):p.add_argument('--'+opt,required=True)
    p.add_argument('--out',type=Path,required=True)
    i=sub.add_parser('ingest',help='validate and stage candidate bundle');store_args(i)
    i.add_argument('--manifest',type=Path,required=True);i.add_argument('--bundle',type=Path,required=True);i.add_argument('--runs',type=Path)
    r=sub.add_parser('render',help='build static site');store_args(r)
    r.add_argument('--out',type=Path,required=True);r.add_argument('--preview',action='store_true');r.add_argument('--png',action='store_true')
    a=sub.add_parser('impact',help='find reverse dependencies');store_args(a);a.add_argument('--id',required=True)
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
