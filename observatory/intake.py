"""Data-only connector intake. Materializes a packet against a pinned checkout.

AI cannot supply trusted hashes, approval state or a run ID. The existing
prepare/ingest implementation remains the authority for all generated records.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
import tempfile

from .production import git_head, prepare, ingest, manifest_id
from .store import (CORE, ROOT, JST, ContractError, key, read_json, read_store,
                    write_json, schema, validate_schema, sha, canonical, validate_record)
from .render import render
from scripts.prepare_scheduled import period_dates

PLACEHOLDER = 'run-' + '0' * 20
MAX_PACKET_BYTES = 2_000_000


def packet_path(packet):
    return Path('intake') / packet['period_type'] / packet['period']['end'] / (packet['base_commit'][:12] + '.json')


def branch_name(packet):
    return 'observatory/intake/' + packet_path(packet).relative_to('intake').with_suffix('').as_posix()


def validate_packet(packet, expected_base, today, profiles=None):
    validate_schema(packet, schema('intake'))
    if packet['base_commit'] != expected_base:
        raise ContractError('stale intake base: regenerate from current main')
    as_of = date.fromisoformat(packet['as_of'])
    if as_of > today:
        raise ContractError('intake cutoff is in the future')
    if packet['period_type'] == 'daily-backfill':
        start = date.fromisoformat(packet['period']['start'])
        end = date.fromisoformat(packet['period']['end'])
        if start != end or end >= as_of:
            raise ContractError('daily backfill must cover one completed calendar day before actual cutoff')
    else:
        start, end, _ = period_dates(packet['period_type'], as_of)
        if packet['period'] != {'start': start, 'end': end}:
            raise ContractError('intake must cover the completed JST calendar period')
    if profiles is None:
        profiles = read_json(ROOT / 'pipelines' / (packet['period_type'] + '.json'))['profiles']
    product_profiles = []
    seen = set()
    for r in packet['records']:
        if not isinstance(r, dict) or r.get('classification') != 'public':
            raise ContractError('intake accepts only public-source core records')
        validate_record(r)
        k = key(r)
        if k in seen:
            raise ContractError('duplicate record in packet')
        seen.add(k)
        # Dates reflect actual observation/creation; event dates remain independent.
        recorded = datetime.fromisoformat(r['recorded_at'].replace('Z', '+00:00'))
        if recorded.tzinfo is None or recorded.astimezone(JST).date() != as_of:
            raise ContractError('recorded_at must be on the actual cutoff day JST')
        if r['type'] == 'product':
            if (r['manifest_id'] != PLACEHOLDER or r['status'] != 'draft' or
                    r['period'] != packet['period'] or r['model'] != packet['model'] or
                    'review_ref' in r):
                raise ContractError('product must be an unapproved packet draft with placeholder run ID')
            product_profiles.append(r['profile'])
        if r['type'] == 'figure' and r['status'] != 'draft':
            raise ContractError('figure must be draft')
    if sorted(product_profiles) != sorted(profiles):
        raise ContractError('packet must include one draft per configured profile')
    return profiles


def materialize(packet_file: Path, *, expected_base: str, store=CORE, runs=ROOT/'runs',
                preview: Path | None = None, today: date | None = None):
    if packet_file.stat().st_size > MAX_PACKET_BYTES:
        raise ContractError('intake exceeds size limit')
    packet = read_json(packet_file)
    validate_packet(packet, expected_base, today or datetime.now(JST).date())
    if git_head() != expected_base:
        raise ContractError('checkout does not match pinned intake base')
    with tempfile.TemporaryDirectory(prefix='observatory-request-') as d:
        request = Path(d)
        m, _ = prepare(store, 'core', packet['period_type'], packet['period']['start'],
                       packet['period']['end'], packet['as_of'], request)
        records = deepcopy(packet['records'])
        for r in records:
            if r['type'] == 'product':
                r['manifest_id'] = m['run_id']
        bundle = {'schema_version':'1.0', 'run_id':m['run_id'], 'model':packet['model'],
                  'records':records, 'notes':packet['notes']}
        path = request/'bundle.json'
        write_json(path, bundle)
        result = ingest(store, 'core', request/'manifest.json', path, runs)
        bundle_out = runs/m['run_id']/'bundle.json'
        if bundle_out.exists():
            if read_json(bundle_out) != bundle:
                raise ContractError('persisted bundle mismatch')
        else:
            write_json(bundle_out, bundle, exclusive=True)
        audit={'schema_version':'1.0','packet_path':packet_path(packet).as_posix(),
               'packet_digest':sha(canonical(packet)), 'base_commit':expected_base,
               'run_id':m['run_id']}
        audit_path=runs/m['run_id']/'intake.json'
        if audit_path.exists():
            if read_json(audit_path)!=audit:raise ContractError('intake audit mismatch')
        else:write_json(audit_path,audit,exclusive=True)
        result['store_records'] = len(read_store(store))
        result['packet_path'] = packet_path(packet).as_posix()
        result['branch'] = branch_name(packet)
        if preview is not None:
            result['preview'] = render(store, 'core', preview, preview=True, png=True)
        return result


def check_intakes(root=ROOT, store=CORE, runs=ROOT/'runs'):
    records=read_store(store)
    audits={}
    for path in sorted(runs.glob('*/intake.json')):
        a=read_json(path)
        if a['run_id']!=path.parent.name or a['packet_path'] in audits:
            raise ContractError('duplicate or mislocated intake audit')
        audits[a['packet_path']]=(a,path.parent)
    packets={p.relative_to(root).as_posix():p for p in (root/'intake').rglob('*.json')}
    if set(packets)!=set(audits):
        raise ContractError('unmaterialized intake or missing packet: do not merge')
    for relative,p in packets.items():
        packet=read_json(p);a,d=audits[relative]
        manifest=read_json(d/'manifest.json');bundle=read_json(d/'bundle.json');receipt=read_json(d/'receipt.json')
        validate_schema(manifest,schema('manifest'));validate_schema(bundle,schema('bundle'))
        validate_packet(packet,a['base_commit'],datetime.now(JST).date(),manifest['profiles'])
        if relative!=packet_path(packet).as_posix() or a['packet_digest']!=sha(canonical(packet)):
            raise ContractError('intake packet hash/path mismatch')
        if (manifest['git_commit']!=packet['base_commit'] or manifest['period_type']!=packet['period_type'] or
                manifest['period']!=packet['period'] or manifest['as_of']!=packet['as_of'] or
                manifest['run_id']!=manifest_id(manifest) or manifest['run_id']!=a['run_id'] or receipt['run_id']!=a['run_id'] or
                receipt['bundle_digest']!=sha(canonical(bundle))):
            raise ContractError('intake manifest/receipt mismatch')
        expected=deepcopy(packet['records'])
        for r in expected:
            if r['type']=='product':r['manifest_id']=manifest['run_id']
        if bundle!={'schema_version':'1.0','run_id':manifest['run_id'],'model':packet['model'],'records':expected,'notes':packet['notes']}:
            raise ContractError('intake bundle mismatch')
        if any(records.get(key(r))!=r for r in expected):
            raise ContractError('materialized records missing or altered')
    return {'intakes':len(packets)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--packet',type=Path)
    p.add_argument('--base')
    p.add_argument('--check',action='store_true')
    p.add_argument('--preview',type=Path)
    a = p.parse_args()
    import json
    if a.check: result=check_intakes()
    else:
        if not a.packet or not a.base:p.error('--packet and --base required')
        result=materialize(a.packet, expected_base=a.base, preview=a.preview)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
