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
import shutil

from .production import git_head, prepare, ingest, manifest_id
from .store import (CORE, ROOT, JST, ContractError, key, read_json, read_store,
                    write_json, schema, validate_schema, sha, canonical, validate_record,
                    record_path, ingest_lock)
from .render import render
from scripts.prepare_scheduled import period_dates

PLACEHOLDER = 'run-' + '0' * 20
MAX_PACKET_BYTES = 2_000_000
MAX_BATCH_RECORDS = 500
BATCH_TYPE = 'daily-backfill-batch'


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


def validate_batch(packet, expected_base, today, profiles_by_path=None):
    """One bounded envelope of chronological daily-backfill packets."""
    validate_schema(packet, schema('intake-batch'))
    if packet['base_commit'] != expected_base:
        raise ContractError('stale batch base: regenerate from current main')
    profiles_by_path = profiles_by_path or {}
    days, seen, product_ids = [], set(), set()
    total = 0
    for child in packet['packets']:
        if child.get('period_type') != 'daily-backfill' or child.get('as_of') != packet['as_of']:
            raise ContractError('batch children must be daily-backfill with the same actual cutoff')
        validate_packet(child, expected_base, today,
                        profiles_by_path.get(packet_path(child).as_posix()))
        days.append(child['period']['end'])
        total += len(child['records'])
        if total > MAX_BATCH_RECORDS:
            raise ContractError('batch exceeds total record limit')
        for r in child['records']:
            k = key(r)
            if k in seen:
                raise ContractError('duplicate record across batch children; reuse references')
            seen.add(k)
            if r['type'] == 'product':
                if r['id'] in product_ids:
                    raise ContractError('product identity reused across batch days')
                product_ids.add(r['id'])
    if days != sorted(set(days)):
        raise ContractError('batch dates must be unique and in ascending order')
    if packet['period'] != {'start': days[0], 'end': days[-1]}:
        raise ContractError('batch period must match the first and last target day')
    return days


def batch_receipt_path(packet):
    return Path('intake-batch-receipts') / packet['period']['end'] / (packet['base_commit'][:12] + '.json')


def batch_receipt(packet, child_audits):
    children = []
    for child in packet['packets']:
        path = packet_path(child).as_posix()
        if path not in child_audits:
            raise ContractError('batch child intake audit missing')
        a = child_audits[path]
        children.append({'day': child['period']['end'], 'packet_path': path,
                         'packet_digest': sha(canonical(child)), 'run_id': a['run_id']})
    return {'schema_version':'1.0', 'packet_path':packet_path(packet).as_posix(),
            'packet_digest':sha(canonical(packet)), 'base_commit':packet['base_commit'],
            'children':children, 'publication':'not-published'}


def check_batches(root, batches, audits, profiles_by_path):
    expected_paths = set()
    assigned = set()
    for relative, path in sorted(batches.items()):
        packet = read_json(path)
        validate_schema(packet, schema('intake-batch'))
        validate_batch(packet, packet['base_commit'], datetime.now(JST).date(), profiles_by_path)
        if relative != packet_path(packet).as_posix():
            raise ContractError('batch packet path mismatch')
        receipt_path = batch_receipt_path(packet)
        expected_paths.add(receipt_path.as_posix())
        child_audits = {}
        for child in packet['packets']:
            rel = packet_path(child).as_posix()
            if rel in assigned:
                raise ContractError('child packet assigned to multiple batches')
            assigned.add(rel)
            if rel not in audits or not (root/rel).is_file() or read_json(root/rel) != child:
                raise ContractError('batch child packet missing or altered')
            child_audits[rel] = audits[rel][0]
        expected = batch_receipt(packet, child_audits)
        if not (root/receipt_path).is_file() or read_json(root/receipt_path) != expected:
            raise ContractError('batch receipt missing or altered')
    actual = {p.relative_to(root).as_posix() for p in (root/'intake-batch-receipts').rglob('*.json')}
    if actual != expected_paths:
        raise ContractError('unmatched batch receipt')
    return len(batches)


def materialize_batch(packet_file, packet, *, expected_base, store, runs, root, preview, today):
    """Validate/materialize on an isolated store; install only new immutable files."""
    days = validate_batch(packet, expected_base, today)
    if git_head() != expected_base:
        raise ContractError('checkout does not match pinned intake base')
    if preview is not None and (preview.resolve().is_relative_to(store.resolve()) or
                               preview.resolve().is_relative_to(runs.resolve())):
        raise ContractError('preview output must be outside record and run stores')
    with ingest_lock(store), tempfile.TemporaryDirectory(prefix='observatory-batch-') as tmp:
        stage = Path(tmp)
        stage_store = stage/'data/core'
        stage_runs = stage/'runs'
        current = read_store(store)
        check_intakes(root, store, runs)
        shutil.copytree(store, stage_store, ignore=shutil.ignore_patterns('.ingest.lock'))
        run_ids, child_audits, results = [], {}, []
        for child in packet['packets']:
            path = packet_path(child)
            if (root/path).exists():
                raise ContractError('batch child packet already exists; re-plan against main')
            child_file = stage/path
            write_json(child_file, child, exclusive=True)
            result = materialize(child_file, expected_base=expected_base, store=stage_store,
                                 runs=stage_runs, root=stage, today=today)
            run_ids.append(result['run_id'])
            results.append(result)
            child_audits[path.as_posix()] = read_json(stage_runs/result['run_id']/'intake.json')
        envelope = stage/packet_path(packet)
        envelope.parent.mkdir(parents=True, exist_ok=True)
        envelope.write_bytes(packet_file.read_bytes())
        receipt = batch_receipt_path(packet)
        write_json(stage/receipt, batch_receipt(packet, child_audits), exclusive=True)
        check_intakes(stage, stage_store, stage_runs)
        combined = read_store(stage_store)
        if any(combined.get(k) != r for k, r in current.items()):
            raise ContractError('batch modified existing record history')
        additions = [r for k, r in combined.items() if k not in current]
        if sum(r['added'] for r in results) != len(additions):
            raise ContractError('batch receipt count mismatch')
        files = [(stage_store/record_path(r), store/record_path(r)) for r in additions]
        files += [(p, runs/p.relative_to(stage_runs)) for p in sorted(stage_runs.rglob('*.json'))]
        packet_paths = [packet_path(packet)] + [packet_path(c) for c in packet['packets']]
        files += [(stage/p, root/p) for p in packet_paths + [receipt]]
        if any(dst.exists() or dst.is_symlink() for _, dst in files):
            raise ContractError('batch output already exists; no immutable output overwritten')
        if preview is not None:
            preview_result = render(stage_store, 'core', preview, preview=True, png=True)
        written = []
        try:
            for src, dst in files:
                dst.parent.mkdir(parents=True, exist_ok=True)
                with dst.open('xb') as out:
                    written.append(dst)
                    out.write(src.read_bytes())
            check_intakes(root, store, runs)
        except Exception:
            for dst in reversed(written):
                dst.unlink(missing_ok=True)
            raise
        result = {'run_ids':run_ids, 'added':len(additions), 'days':days,
                  'store_records':len(combined), 'packet_path':packet_path(packet).as_posix(),
                  'packet_paths':[p.as_posix() for p in packet_paths],
                  'batch_receipt_path':receipt.as_posix(), 'branch':branch_name(packet),
                  'warnings':sorted({w for r in results for w in r.get('warnings', [])})}
        if preview is not None:
            result['preview'] = preview_result
        return result


def materialize(packet_file: Path, *, expected_base: str, store=CORE, runs=ROOT/'runs',
                root=ROOT, preview: Path | None = None, today: date | None = None):
    if packet_file.stat().st_size > MAX_PACKET_BYTES:
        raise ContractError('intake exceeds size limit')
    packet = read_json(packet_file)
    today = today or datetime.now(JST).date()
    if isinstance(packet, dict) and packet.get('period_type') == BATCH_TYPE:
        return materialize_batch(packet_file, packet, expected_base=expected_base,
                                 store=store, runs=runs, root=root, preview=preview, today=today)
    validate_packet(packet, expected_base, today)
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
    all_packets={p.relative_to(root).as_posix():p for p in (root/'intake').rglob('*.json')}
    batches={k:p for k,p in all_packets.items() if k.startswith('intake/'+BATCH_TYPE+'/')}
    packets={k:p for k,p in all_packets.items() if k not in batches}
    profiles_by_path={}
    if set(packets)!=set(audits):
        raise ContractError('unmaterialized intake or missing packet: do not merge')
    for relative,p in packets.items():
        packet=read_json(p);a,d=audits[relative]
        manifest=read_json(d/'manifest.json');bundle=read_json(d/'bundle.json');receipt=read_json(d/'receipt.json')
        validate_schema(manifest,schema('manifest'));validate_schema(bundle,schema('bundle'))
        validate_packet(packet,a['base_commit'],datetime.now(JST).date(),manifest['profiles'])
        profiles_by_path[relative]=manifest['profiles']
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
    result={'intakes':len(packets)}
    count=check_batches(root,batches,audits,profiles_by_path)
    if count:
        result['batches']=count
    return result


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
