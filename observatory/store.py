from __future__ import annotations

import hashlib
import json
import os
import re
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'data/core'
JST = ZoneInfo('Asia/Tokyo')
DIRECTORY = {
    'source': 'sources', 'claim': 'claims', 'event': 'events', 'entity': 'entities',
    'relation': 'relations', 'candidate': 'candidates', 'insight': 'insights',
    'hypothesis': 'hypotheses', 'figure': 'figures', 'product': 'products',
    'policy': 'policies', 'demand': 'demands', 'capability': 'capabilities',
    'opportunity': 'opportunities', 'window': 'windows', 'validation': 'validations',
    'capital_conversion': 'capital-conversions', 'decision': 'decisions', 'feedback': 'feedback',
}
CORE_TYPES = set(list(DIRECTORY)[:10])


class ContractError(ValueError):
    """Invalid or inconsistent candidate data."""


def _pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ContractError(f'duplicate JSON key: {k}')
        result[k] = v
    return result


def _invalid_constant(s):
    raise ContractError(f'invalid JSON constant: {s}')


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_pairs,
                      parse_constant=_invalid_constant)


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, obj, *, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        f.write('\n')


def schema(name: str):
    return read_json(ROOT / 'contracts/schemas' / f'{name}.schema.json')


RECORD_SCHEMA = schema('record')
VARIANTS = {v['properties']['type']['const']: {**v, '$defs': RECORD_SCHEMA['$defs']}
            for v in RECORD_SCHEMA['oneOf']}


def validate_schema(obj, contract):
    errors = list(Draft202012Validator(contract, format_checker=FormatChecker()).iter_errors(obj))
    if errors:
        e = errors[0]
        loc = '/'.join(map(str, e.absolute_path)) or '$'
        # Avoid logging raw record contents (especially in overlay mode).
        raise ContractError(f'schema violation at {loc} ({e.validator})')


def validate_record(r):
    if not isinstance(r, dict) or r.get('type') not in VARIANTS:
        raise ContractError('unknown record type')
    validate_schema(r, VARIANTS[r['type']])


def key(r):
    return r['id'], r['revision']


def ref(r):
    return {'id': r['id'], 'revision': r['revision']}


def record_path(r):
    return Path(DIRECTORY[r['type']]) / f"{r['id']}.v{r['revision']}.json"


def references(obj):
    """Walk exact typed revision references (not arbitrary embedded strings)."""
    if isinstance(obj, dict):
        if set(obj) == {'id', 'revision'}:
            yield key(obj)
        else:
            for v in obj.values():
                yield from references(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from references(v)


def read_store(store: Path):
    if not store.is_dir():
        raise ContractError('record store does not exist')
    if store.is_symlink():
        raise ContractError('symlinked stores are not supported')
    records = {}
    for p in sorted(store.rglob('*.json')):
        if p.is_symlink() or any(a.is_symlink() for a in p.parents if a != store.parent):
            raise ContractError('symlinked record paths are prohibited')
        r = read_json(p)
        validate_record(r)
        if p.relative_to(store) != record_path(r):
            raise ContractError(f'invalid path for {r["id"]} revision {r["revision"]}')
        if key(r) in records:
            raise ContractError('duplicate record identity')
        records[key(r)] = r
    return records


def digest(records):
    return sha(canonical([records[k] for k in sorted(records)]))


def latest(records, as_of=None):
    by_id = {}
    for r in records.values():
        when = datetime.fromisoformat(r['recorded_at'].replace('Z', '+00:00')).astimezone(JST).date().isoformat()
        if as_of and when > as_of:
            continue
        if r['id'] not in by_id or r['revision'] > by_id[r['id']]['revision']:
            by_id[r['id']] = r
    return by_id


def ancestors(r, records):
    visited, todo = set(), list(references(r))
    while todo:
        k = todo.pop()
        if k in visited:
            continue
        if k not in records:
            raise ContractError(f'unresolved reference {k[0]}.v{k[1]}')
        visited.add(k)
        todo.extend(references(records[k]))
    return visited


def stale_references(r, records):
    newest = latest(records)
    return sorted(k for k in ancestors(r, records) if newest[k[0]]['revision'] != k[1])


def impacted(records, id_):
    """Transitive reverse dependency search across immutable revisions."""
    if id_ not in {k[0] for k in records}:
        raise ContractError('unknown impact target')
    affected = {k for k in records if k[0] == id_}
    while True:
        new = {k for k, r in records.items() if k not in affected and any(x in affected for x in references(r))}
        if not new:
            break
        affected.update(new)
    return [ref(records[k]) | {'type': records[k]['type'], 'status': records[k]['status']}
            for k in sorted(affected) if k[0] != id_]


def _url_identity(url):
    s = urlsplit(url)
    return urlunsplit((s.scheme.lower(), s.netloc.lower(), s.path.rstrip('/'), s.query, ''))


def validate_store(records, mode='core', *, public_records=None):
    if mode not in {'core', 'demo', 'overlay'}:
        raise ContractError('invalid store mode')
    public_records = public_records or {}
    if public_records and mode != 'overlay':
        raise ContractError('core cross-reference is allowed only in overlay mode')
    if set(records) & set(public_records) or {k[0] for k in records} & {k[0] for k in public_records}:
        raise ContractError('overlay must not redefine core identities')
    universe = public_records | records
    by_id = {}
    warnings = []
    for k, r in records.items():
        validate_record(r)
        if k != key(r):
            raise ContractError('record key mismatch')
        allowed = {'public'} if mode == 'core' else {'demo'} if mode == 'demo' else {'internal', 'restricted'}
        if r['classification'] not in allowed:
            raise ContractError(f'classification rejected: {r["id"]}')
        if mode == 'core' and r['type'] not in CORE_TYPES:
            raise ContractError(f'organization-specific record in core: {r["id"]}')
        by_id.setdefault(r['id'], []).append(r)
        for target in references(r):
            if target not in universe:
                raise ContractError(f'{r["id"]}: unresolved reference {target[0]}.v{target[1]}')
            if target == k:
                raise ContractError(f'{r["id"]}: self reference')
            c = universe[target]['classification']
            if r['classification'] == 'internal' and c == 'restricted':
                raise ContractError(f'{r["id"]}: restricted reference in internal record')
    for id_, revisions in by_id.items():
        seq = sorted(revisions, key=lambda r: r['revision'])
        if [r['revision'] for r in seq] != list(range(1, len(seq)+1)):
            raise ContractError(f'{id_}: revision gap')
        if len({(r['type'], r['classification']) for r in seq}) != 1:
            raise ContractError(f'{id_}: type/classification changed')
        times = [datetime.fromisoformat(r['recorded_at'].replace('Z','+00:00')) for r in seq]
        if times != sorted(times):
            raise ContractError(f'{id_}: revision timestamps out of order')

    def expect(r, refs, types, states=None):
        for x in refs:
            t = universe[key(x)]
            if t['type'] not in types or (states and t['status'] not in states):
                raise ContractError(f'{r["id"]}: unexpected reference type/status {x["id"]}')

    def evidence(r, required=False):
        entries = r.get('evidence', [])
        if required and not entries:
            raise ContractError(f'{r["id"]}: verified assertion needs evidence')
        expect(r, [e['source'] for e in entries], {'source'}, {'verified'} if required else None)

    def date_range(r, start, end):
        if r.get(start) and r.get(end) and r[start] > r[end]:
            raise ContractError(f'{r["id"]}: invalid date range')

    for r in records.values():
        t, s = r['type'], r['status']
        if t in {'claim','entity','relation','candidate'}:
            evidence(r, s in {'verified','established'})
        if t == 'source':
            if r['published_on'] and r['published_on'] > r['retrieved_on']:
                raise ContractError(f'{r["id"]}: source published after retrieval')
            if not urlsplit(r['url']).hostname:
                raise ContractError(f'{r["id"]}: URL needs host')
        elif t == 'event':
            expect(r, r['claim_refs'], {'claim'}, {'verified'} if s == 'verified' else None)
            expect(r, r['entity_refs'], {'entity'})
            if s == 'verified' and not r['claim_refs']:
                raise ContractError(f'{r["id"]}: verified event needs claims')
            if r['published_on'] and r['published_on'] > r['observed_on']:
                raise ContractError(f'{r["id"]}: observed before publication')
        elif t == 'entity':
            date_range(r, 'first_observed_on', 'last_reviewed_on')
            if s == 'merged':
                if 'merged_into' not in r or r['merged_into']['id'] == r['id']:
                    raise ContractError(f'{r["id"]}: merged entity requires distinct target')
                expect(r, [r['merged_into']], {'entity'})
        elif t == 'relation':
            expect(r, [r['subject'],r['object']], {'entity'})
            if r['subject']['id'] == r['object']['id']:
                raise ContractError(f'{r["id"]}: relation to same entity')
            date_range(r,'effective_from','effective_until')
        elif t == 'candidate':
            expect(r, r['possible_matches'], {'entity'})
            if s == 'resolved' and 'resolved_to' not in r:
                raise ContractError(f'{r["id"]}: resolved candidate lacks target')
            if 'resolved_to' in r:
                expect(r, [r['resolved_to']], {'entity'})
        elif t == 'insight':
            expect(r, r['evidence_refs'], {'source','claim','event','entity','relation','insight','hypothesis'})
            if not r['evidence_refs']:
                raise ContractError(f'{r["id"]}: insight needs references')
        elif t == 'hypothesis':
            expect(r, r['support_refs']+r['counterevidence_refs'], {'source','claim','event','entity','relation','insight','hypothesis'})
            if s == 'supported' and not r['support_refs']:
                raise ContractError(f'{r["id"]}: supported hypothesis lacks evidence')
            if s == 'refuted' and not r['counterevidence_refs']:
                raise ContractError(f'{r["id"]}: refuted hypothesis lacks counterevidence')
        elif t == 'figure':
            if r['figure_kind'] == 'quantitative':
                if not r.get('data') or not r.get('unit') or not r.get('evaluation_conditions') or r.get('nodes') or r.get('edges'):
                    raise ContractError(f'{r["id"]}: quantitative figure needs data, unit and conditions only')
                if len({d['label'] for d in r['data']}) != len(r['data']):
                    raise ContractError(f'{r["id"]}: duplicate chart label')
                if r['evidence_type'] == 'conceptual':
                    raise ContractError(f'{r["id"]}: quantitative figure must be measured or hypothetical')
            else:
                nodes = r.get('nodes', [])
                ids = {n['id'] for n in nodes}
                pos = {(n['column'],n['row']) for n in nodes}
                if not nodes or len(ids) != len(nodes) or len(pos) != len(nodes) or r.get('data'):
                    raise ContractError(f'{r["id"]}: invalid graph nodes or positions')
                for e in r.get('edges',[]):
                    if e['from'] not in ids or e['to'] not in ids or e['from'] == e['to']:
                        raise ContractError(f'{r["id"]}: invalid edge endpoints')
            if r['evidence_type'] == 'measured':
                if not r['refs'] or not r.get('evaluation_conditions'):
                    raise ContractError(f'{r["id"]}: measured figure needs references and conditions')
                expect(r,r['refs'],{'claim'},{'verified'})
        elif t == 'product':
            if r['period']['start'] > r['period']['end']:
                raise ContractError(f'{r["id"]}: invalid product period')
            expect(r, r['figure_refs'], {'figure'}, {'reviewed'} if s == 'approved' else None)
            if s == 'approved' and not r.get('review_ref'):
                raise ContractError(f'{r["id"]}: approved product lacks review reference')
            for sec in r['sections']:
                for b in sec['blocks']:
                    if b['kind'] == 'fact':
                        if not b['refs']:
                            raise ContractError(f'{r["id"]}: fact needs claim reference')
                        expect(r,b['refs'],{'claim'},{'verified'})
                    elif b['kind'] == 'hypothesis':
                        if not b['refs']:
                            raise ContractError(f'{r["id"]}: hypothesis needs hypothesis reference')
                        expect(r,b['refs'],{'hypothesis'})
                    elif b['kind'] == 'analysis' and not b['refs']:
                        raise ContractError(f'{r["id"]}: analysis needs references')
        elif t == 'policy':
            date_range(r,'effective_from','effective_until')
            if s == 'approved' and not r.get('approval_ref'):
                raise ContractError(f'{r["id"]}: approved policy needs approval reference')
        elif t in {'demand','capability','opportunity'}:
            if s in {'confirmed','active'} and not r.get('confirmation_ref'):
                raise ContractError(f'{r["id"]}: confirmed resource needs confirmation reference')
            if t == 'opportunity':
                expect(r,r['demand_refs'],{'demand'})
                expect(r,r['capability_refs'],{'capability'})
        elif t == 'window':
            expect(r,[r['opportunity_ref']],{'opportunity'})
            date_range(r,'expected_start','expected_end')
            if s in {'open','captured'} and (not r.get('confirmation_ref') or any(c['state']!='met' or not c['refs'] for c in r['conditions'])):
                raise ContractError(f'{r["id"]}: open window requires confirmed conditions and evidence')
        elif t == 'validation':
            expect(r,[r['opportunity_ref']],{'opportunity'})
            expect(r,r['hypothesis_refs'],{'hypothesis'})
            if s in {'authorized','running','completed'} and not r.get('authorization_ref'):
                raise ContractError(f'{r["id"]}: validation requires authorization')
            if s == 'completed' and not r.get('result'):
                raise ContractError(f'{r["id"]}: completed validation needs results')
        elif t == 'capital_conversion':
            expect(r,[r['opportunity_ref']],{'opportunity'})
            if s in {'agreed','acquired','realized'} and (not r.get('confirmation_ref') or not r['evidence_refs']):
                raise ContractError(f'{r["id"]}: capital conversion requires confirmation and evidence')
        elif t == 'decision' and s == 'approved' and (not r.get('decider_ref') or not r.get('approval_ref')):
            raise ContractError(f'{r["id"]}: decision requires human approval reference')

    url_ids, event_keys, identities, names = {}, {}, {}, {}
    for r in latest(records).values():
        t = r['type']
        if t == 'source' and r['status'] != 'rejected':
            u = _url_identity(r['url'])
            if u in url_ids:
                raise ContractError(f'duplicate source URL: {r["id"]}, {url_ids[u]}')
            url_ids[u] = r['id']
        elif t == 'event':
            if r['event_key'] in event_keys:
                raise ContractError(f'duplicate event key: {r["id"]}')
            event_keys[r['event_key']] = r['id']
        elif t == 'entity' and r['status'] not in {'merged','deprecated','rejected'}:
            for uri in r['identity_uris']:
                u = _url_identity(uri)
                if u in identities and identities[u] != r['id']:
                    raise ContractError(f'duplicate entity identity URI: {r["id"]}')
                identities[u] = r['id']
            for name in [r['canonical_name'],*r['aliases']]:
                n = (r['entity_type'], ' '.join(name.casefold().split()))
                if n in names and names[n] != r['id']:
                    warnings.append(f'entity name ambiguity: {r["id"]} / {names[n]}')
                names[n] = r['id']
    return sorted(set(warnings))


@contextmanager
def ingest_lock(store):
    path = store / '.ingest.lock'
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as e:
        raise ContractError('ingest lock exists; inspect interrupted run before retry') from e
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)
