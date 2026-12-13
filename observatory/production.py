from __future__ import annotations

import json
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path

from .lexicon import export_lexicon, guard_ai_lexicon
from .editions import validate_edition_group
from .store import (ROOT, CORE, JST, ContractError, canonical, sha, read_json, write_json,
                    schema, validate_schema, validate_record, read_store, validate_store,
                    key, ref, latest, ancestors, digest, record_path, ingest_lock)


def git_head():
    result = subprocess.run(['git','-C',str(ROOT),'rev-parse','HEAD'],capture_output=True,text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def manifest_id(payload):
    return 'run-' + sha(canonical({k:v for k,v in payload.items() if k != 'run_id'}))[:20]


def _config_paths(period):
    path = f'pipelines/{period}.json'
    pipeline = read_json(ROOT / path)
    registry = read_json(ROOT / 'rules/registry.json')
    rules = sorted(registry['rules'],key=lambda r: (-r['priority'],r['id']))
    paths = [path, 'rules/registry.json', 'config/observation.json', 'sources/registry.json',
             'design/tokens.json','contracts/schemas/record.schema.json',
             'contracts/schemas/bundle.schema.json','contracts/schemas/manifest.schema.json',
             'AGENTS.md','config/lexicon.json','contracts/schemas/lexicon-mentions.schema.json',
             'observatory/lexicon.py','observatory/production.py',
             'config/edition-contracts.json','observatory/editions.py']
    # The approved design foundation is an input to the agent, not the legacy renderer.
    foundation = 'design/themes/quiet-intelligence.json'
    paths += [foundation, *read_json(ROOT / foundation)['token_files']]
    paths += [r['path'] for r in rules if 'all' in r['scope'] or period in r['scope']]
    paths += [f'profiles/{n}.json' for n in pipeline['profiles']]
    paths += [f'skills/{n}/SKILL.md' for n in pipeline['steps']]
    return pipeline, rules, list(dict.fromkeys(paths))


def config_hashes(paths):
    return [{'path':p,'sha256':sha((ROOT / p).read_bytes())} for p in paths]


def prepare(store: Path, mode, period, start, end, as_of, out: Path):
    if mode not in {'core','demo'}:
        raise ContractError('overlay production requires an approved adapter; not enabled in this MVP')
    for d in (start,end,as_of):
        date.fromisoformat(d)
    if not start <= end <= as_of:
        raise ContractError('period must satisfy start <= end <= as-of')
    if period == 'daily-backfill' and not (start == end < as_of):
        raise ContractError('daily backfill must cover one completed calendar day before actual cutoff')
    if out.resolve().is_relative_to(store.resolve()):
        raise ContractError('request output must be outside record store')
    records = read_store(store)
    warnings = validate_store(records, mode)
    current = latest(records, as_of)
    pipeline, rules, paths = _config_paths(period)
    limit = read_json(ROOT/'config/observation.json')['context_limit']

    def relevance(r):
        t = r['type']
        if t == 'event':
            in_period = any(d and start <= d <= end for d in (r['occurred_on'],r['published_on'],r['observed_on']))
            return 0 if in_period else 4
        if t in {'entity','candidate','relation'}:
            return 1
        if t in {'insight','hypothesis'}:
            return 2
        if t in {'source','claim'}:
            return 3
        return 5
    ordered = sorted(current.values(),key=lambda r:(relevance(r),r['id']))
    # Include dependency closure. Never truncate an individual record. Limit is a soft
    # budget: a selected record's exact referenced versions must remain available.
    selected = set()
    for r in ordered:
        extra = {key(r)} | ancestors(r, records)
        if len(selected | extra) > limit:
            continue
        selected.update(extra)
    context = [records[k] for k in sorted(selected)]
    truncated = any(key(r) not in selected for r in ordered)
    manifest = {
        'schema_version':'1.0', 'period_type':period, 'period':{'start':start,'end':end},
        'as_of':as_of, 'mode':mode, 'snapshot_digest':digest(records),'git_commit':git_head(),
        'config_files':config_hashes(paths),'context_refs':[ref(r) for r in context],
        'profiles':pipeline['profiles'],'context_truncated':truncated,
    }
    manifest['run_id'] = manifest_id(manifest)
    validate_schema(manifest, schema('manifest'))
    out.mkdir(parents=True,exist_ok=True)
    write_json(out/'manifest.json',manifest)
    write_json(out/'context.json',context)
    # Full compact index is intentionally separate from the bounded semantic context.
    export_lexicon(records, mode, start, end, as_of, out)
    write_json(out/'watchlist.json',{
        'seed_sources':read_json(ROOT/'sources/registry.json'),
        'observation_plan':'observation-plan.json', 'full_lexicon_index':'lexicon-index.json',
        'verified_entity_candidates':[{'ref':ref(r),'name':r['canonical_name'],'aliases':r['aliases'],'uris':r['identity_uris']}
              for r in current.values() if r['type']=='entity' and r['status'] in {'verified','established'}][:limit],
        'unresolved_candidates':[{'ref':ref(r),'term':r['raw_term']} for r in current.values()
              if r['type']=='candidate' and r['status']=='candidate'][:limit],
        'note':'候補は調査対象であり、アクセス許可や出典の正しさを保証しない。',
    })
    for name in ('record','bundle','manifest','lexicon-mentions'):
        shutil.copyfile(ROOT/'contracts/schemas'/f'{name}.schema.json',out/f'{name}.schema.json')
    parts=[f'# Production request — {manifest["run_id"]}',
           f'対象期間: {start}〜{end}（JST）、調査カットオフ: {as_of}、周期: {period}、mode: {mode}。',
           '入力ファイル: manifest.json, context.json, watchlist.json, lexicon-index.json, lexicon-delta.json, observation-plan.json, record.schema.json, bundle.schema.json。',
           '語彙の照合は全件lexicon-index.jsonを使う。既存の名称・別名・日本語名・識別URIを確認し、名称だけでは同一性を確定しない。',
           '観測はobservation-plan.jsonを参考に、未確認語彙と未知領域の探索も実施する。検索計画はアクセス許可ではない。',
           '既存Entityの意味・名称・分類変更や統合は人によるレビューを要する。候補として提案し、勝手に上書きしない。',
           '以下のルールとSkillに従い、Webの一次情報で事実を再確認し、bundle.schema.jsonに合うJSONを返す。',
           'bundle.run_idはmanifest.run_idと一致させる。modelには実際に使用したモデル名（取得できない場合はunknownと明記）。',
           '新規recordはrevision=1、訂正は現在のrevision+1。既存データを上書きしない。すべての参照をIDとrevisionで記述する。',
           '生成物はdraft。未確認の名称・主張はcandidate/draft。内部の資金・需要・合意を推測しない。',
           '新規Productはconfig/edition-contracts.jsonの見出し・kind・本文文字数・Fig数に従う。根拠不足時は限定形式を利用し、情報を水増ししない。',
           '同名異義、既存ID、改訂の確認には必要に応じてリポジトリの全recordを参照する。contextが切り詰められている場合は不足情報を確認する。',
           '出力はJSONの候補bundleのみ。人の承認・公開・外部送信は行わない。',
           ('架空のDEMO専用。実在の外部事象として扱わず、新たな実ニュースを混ぜない。' if mode=='demo' else
            'Coreは公開情報ベースのrecordのみ。社内機密・内部情報を入力しない。'),
           '\n## Manifest\n```json\n'+json.dumps(manifest,ensure_ascii=False,indent=2)+'\n```']
    # Attach rule, profile and skill text; contracts are supplied separately.
    for path in paths:
        if path.startswith(('contracts/','observatory/')):
            continue
        parts += [f'\n## {path}', (ROOT/path).read_text(encoding='utf-8')]
    (out/'agent-request.md').write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
    return manifest,warnings


def ingest(store: Path, mode, manifest_path: Path, bundle_path: Path, runs: Path):
    if mode not in {'core','demo'}:
        raise ContractError('overlay ingestion disabled in MVP')
    if runs.resolve().is_relative_to(store.resolve()):
        raise ContractError('run receipts must be outside record store')
    manifest, bundle = read_json(manifest_path), read_json(bundle_path)
    validate_schema(manifest,schema('manifest'))
    if manifest['run_id'] != manifest_id(manifest):
        raise ContractError('manifest identity mismatch')
    if manifest['mode'] != mode or manifest['run_id'] != bundle.get('run_id'):
        raise ContractError('bundle run/mode mismatch')
    validate_schema(bundle,schema('bundle'))
    candidates = {}
    for r in bundle['records']:
        validate_record(r)
        k = key(r)
        if k in candidates:
            raise ContractError('duplicate record in bundle')
        if r['type'] == 'product':
            if (r['status'] != 'draft' or r['manifest_id'] != manifest['run_id'] or
                r['period'] != manifest['period'] or r['model'] != bundle['model'] or
                r['profile'] not in manifest['profiles'] or 'review_ref' in r):
                raise ContractError('AI bundle product must be draft and match manifest/profile/model/period')
        if r['type']=='figure' and r['status'] != 'draft':
            raise ContractError('AI figures must be draft')
        candidates[k]=r
    run_dir = runs / manifest['run_id']
    receipt_path = run_dir/'receipt.json'
    with ingest_lock(store):
        current=read_store(store)
        validate_store(current,mode)
        bundle_digest=sha(canonical(bundle))
        if receipt_path.exists():
            existing=read_json(receipt_path)
            if existing['bundle_digest'] != bundle_digest:
                raise ContractError('run already accepted a different bundle; prepare a new run')
            if any(k not in current or current[k] != r for k,r in candidates.items()):
                raise ContractError('run receipt exists but records missing or altered')
            return {'added':0,'idempotent':True,'run_id':manifest['run_id']}
        # Verify the configuration snapshot too, not just the data snapshot.
        _,_,expected_paths = _config_paths(manifest['period_type'])
        if config_hashes(expected_paths) != manifest['config_files']:
            raise ContractError('config changed since prepare; prepare again')
        if digest(current) != manifest['snapshot_digest']:
            raise ContractError('knowledge snapshot changed since prepare; prepare again')
        if any(k in current and current[k] != r for k,r in candidates.items()):
            raise ContractError('immutable record revision conflict')
        guard_ai_lexicon(current, candidates)
        if mode=='core':
            validate_edition_group([r for k,r in candidates.items() if k not in current and r['type']=='product'])
        combined=current|candidates
        warnings=validate_store(combined,mode)
        new = [r for k,r in candidates.items() if k not in current]
        receipt={'run_id':manifest['run_id'],'model':bundle['model'],'bundle_digest':bundle_digest,
                 'accepted_at':datetime.now(JST).isoformat(),'added':[ref(r) for r in new],
                 'publication':'not-published','warnings':warnings}
        # Exclusive creation: no overwrite of existing immutable records. Roll back files
        # written by this invocation if an exception occurs. Abrupt process death still
        # requires operator inspection, as documented.
        written=[]
        try:
            if (run_dir/'manifest.json').exists():
                raise ContractError('incomplete run exists; inspect it before retry')
            for path,obj in [(store/record_path(r),r) for r in new]+[(run_dir/'manifest.json',manifest),(receipt_path,receipt)]:
                if path.exists():
                    raise ContractError('immutable output already exists')
                written.append(path)
                write_json(path,obj,exclusive=True)
        except Exception:
            for path in reversed(written):
                path.unlink(missing_ok=True)
            raise
    return {'added':len(new),'idempotent':False,'run_id':manifest['run_id'],'warnings':warnings}
