"""Read-only BizDev planning over an isolated organization overlay.

A recorded confirmation is not an independently authenticated approval. This
module proposes review items; it never creates demand, advances a phase, opens
windows, allocates funds, or publishes. It does not import data into Core.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
import json
import sys

from .store import (ROOT, CORE, JST, ContractError, read_store, validate_store,
                    latest, key, ref, ancestors, digest, read_json,
                    write_json, validate_schema, canonical, sha)

DEMO = ROOT / 'examples/bizdev/data'
DEMO_PLAN = ROOT / 'examples/bizdev/stakeholders.json'
CONFIG = ROOT / 'extensions/bizdev/config.json'
PLAN_SCHEMA = ROOT / 'extensions/bizdev/stakeholder-plan.schema.json'


def recorded_day(r):
    return datetime.fromisoformat(r['recorded_at'].replace('Z', '+00:00')).astimezone(JST).date().isoformat()


def snapshot(records, as_of):
    return {k:r for k,r in records.items() if recorded_day(r) <= as_of}


def effective_policies(records, as_of):
    """A future-effective revision must not silently replace today's policy.

    Select the latest *effective* approved/retired revision of each policy.
    Proposed changes never supersede an approved rule; effective retirement or
    expiry does not fall back to a superseded older revision.
    """
    selected = {}
    for r in sorted(snapshot(records, as_of).values(), key=lambda r:r['revision']):
        if r['type']=='policy' and r['status'] in {'approved','retired'} and r['effective_from']<=as_of:
            selected[r['id']]=r
    return {i:r for i,r in selected.items() if r['status']=='approved' and
            (r['effective_until'] is None or r['effective_until']>=as_of)}


def policy_changes(records, previous, as_of):
    old,new=effective_policies(records,previous),effective_policies(records,as_of)
    result=[]
    for i in sorted(old.keys()|new.keys()):
        a,b=old.get(i),new.get(i)
        if a==b:continue
        result.append({'id':i,'change':'activated' if a is None else 'deactivated' if b is None else 'revised',
                       'before':ref(a) if a else None,'after':ref(b) if b else None,
                       'focus_added':sorted(set(b['focus_domains'] if b else [])-set(a['focus_domains'] if a else [])),
                       'focus_removed':sorted(set(a['focus_domains'] if a else [])-set(b['focus_domains'] if b else [])),
                       'constraints_added':sorted(set(b['constraints'] if b else [])-set(a['constraints'] if a else [])),
                       'constraints_removed':sorted(set(a['constraints'] if a else [])-set(b['constraints'] if b else []))})
    return result


def inspect(core, overlay, *, as_of, previous=None, plans=None):
    """Return a derived review. All assertions are based on typed, pinned records."""
    date.fromisoformat(as_of)
    if previous:
        date.fromisoformat(previous)
        if previous>as_of:raise ContractError('previous date is after review cutoff')
    warnings=validate_store(core,'core')+validate_store(overlay,'overlay',public_records=core)
    c,o=snapshot(core,as_of),snapshot(overlay,as_of)
    # A past view must not see records registered after the cutoff, including
    # transitive dependencies. Reject inconsistent historical views, not guess.
    validate_store(c,'core');validate_store(o,'overlay',public_records=c)
    universe=c|o
    current=latest(universe)
    local=latest(o)
    policies=effective_policies(o,as_of)
    by_type=defaultdict(list)
    for r in sorted(local.values(),key=lambda r:r['id']):by_type[r['type']].append(r)
    cfg=read_json(CONFIG)
    changes=policy_changes(o,previous,as_of) if previous else []
    bad={'disputed','rejected','retracted','merged','deprecated','retired','corrected','superseded','withdrawn','refuted','revoked','unavailable','closed','stopped'}

    def issues(refs):
        defects=set()
        for x in refs:
            k=key(x)
            if k not in universe:raise ContractError('reference unavailable at review cutoff')
            for target in {k}|ancestors(universe[k],universe):
                r=universe[target]
                # A future-effective policy is not the effective revision today.
                if r['type']=='policy':
                    if r['id'] not in policies or key(policies[r['id']])!=target:
                        defects.add(('inactive-policy',target[0],target[1]))
                elif key(current[r['id']])!=target:
                    defects.add(('stale-reference',target[0],target[1]))
                if r['status'] in bad: defects.add(('adverse-status',target[0],target[1]))
        return [{'reason':r,'id':i,'revision':v} for r,i,v in sorted(defects)]

    def live_record(r):
        return not issues([ref(r)])

    def confirmed(r):
        return bool(r['status']=='confirmed' and r.get('confirmation_ref') and r.get('evidence_refs') and
                    (r['type']!='demand' or r['observed_on']<=as_of) and live_record(r))

    def explicit_confirmation(r):
        """Evidence that a human-controlled overlay status was recorded, not proof of truth."""
        if r['id'] not in local or not live_record(r):return False
        if r['type'] in {'demand','capability'}:return confirmed(r)
        if r['type']=='opportunity':return r['status'] in {'active','confirmed'} and bool(r.get('owner_ref') and r.get('confirmation_ref') and r['evidence_refs'])
        if r['type']=='decision':return (r['status']=='approved' and bool(r.get('approval_ref') and r.get('decider_ref')) and bool(r.get('effective_on')) and r['effective_on']<=as_of)
        if r['type']=='policy':return r['id'] in policies and key(policies[r['id']])==key(r)
        if r['type']=='validation':return r['status']=='completed' and bool(r.get('result') and r.get('authorization_ref'))
        if r['type']=='capital_conversion':return r['status'] in {'acquired','realized'} and bool(r.get('confirmation_ref') and r['evidence_refs'])
        return False

    def condition(x):
        problems=issues(x['refs'])
        support=any(explicit_confirmation(universe[key(y)]) for y in x['refs'])
        # Public research can support technical plausibility, not an internal
        # budget/access/authority claim. Met without explicit local evidence is
        # treated as requiring confirmation, never converted to an open window.
        state=x['state']
        if state=='met' and (not x['refs'] or problems or not support):state='review-required'
        return {'name':x['name'],'recorded_state':x['state'],'review_state':state,
                'refs':x['refs'],'issues':problems,'recorded_local_confirmation':support}

    def entity_links(r):
        result=set()
        for x in r.get('evidence_refs',[]):
            k=key(x)
            if issues([x]):continue
            for target in {k}|ancestors(universe[k],universe):
                ent=c.get(target)
                if ent and ent['type']=='entity' and ent['status'] in {'verified','established'}:result.add(ent['id'])
        return result

    # Exact, explainable candidate matches only. No text similarity marketed as
    # demand, no inferred willingness, no probability or automatic contact.
    capability_index=defaultdict(set)
    capabilities={r['id']:r for r in by_type['capability'] if r['status']!='unavailable'}
    for r in capabilities.values():
        for i in entity_links(r):capability_index[i].add(r['id'])
    matches=[]
    for d in by_type['demand']:
        if d['status']=='closed' or d['observed_on']>as_of:continue
        shared=defaultdict(set)
        for i in entity_links(d):
            for cid in capability_index[i]:shared[cid].add(i)
        matches.extend({'demand_ref':ref(d),'capability_ref':ref(capabilities[cid]),
                        'shared_entity_refs':[ref(current[i]) for i in sorted(ids)],
                        'demand_recorded_confirmed':confirmed(d),'capability_recorded_confirmed':confirmed(capabilities[cid]),
                        'state':'connection-hypothesis','next_action':'担当者が用途・制約・協力意向を確認する'}
                       for cid,ids in sorted(shared.items(),key=lambda x:(-len(x[1]),x[0])))
    # Optional, separately permissioned role/ownership plan. A plan cannot
    # confer authority. Any recorded confirmation must cite an explicit
    # local confirmation and be current at the review date.
    plan_by_opp={}
    if plans is not None:
        validate_schema(plans,read_json(PLAN_SCHEMA))
        for p in plans['opportunities']:
            oid=p['opportunity_ref']['id']
            if oid in plan_by_opp:raise ContractError('duplicate stakeholder plan')
            if oid not in local or local[oid]['type']!='opportunity' or key(p['opportunity_ref'])!=key(local[oid]):
                raise ContractError('stakeholder plan must reference current opportunity')
            if p['as_of']>as_of or recorded_day(local[oid])>p['as_of']:
                raise ContractError('stakeholder plan outside opportunity recording dates')
            if p['classification']=='internal' and local[oid]['classification']=='restricted':
                raise ContractError('restricted opportunity in internal stakeholder plan')
            for group in ('roles','ownership'):
                for name,field in p[group].items():
                    if name not in cfg[group]:raise ContractError('unknown role/ownership field')
                    if p['classification']=='internal' and any(universe.get(key(x),{}).get('classification')=='restricted' for x in field['refs']):
                        raise ContractError('restricted reference in internal stakeholder plan')
                    problems=issues(field['refs'])
                    if any(recorded_day(universe[key(x)])>p['as_of'] for x in field['refs']):
                        raise ContractError('stakeholder evidence recorded after plan cutoff')
                    support=any(explicit_confirmation(universe[key(x)]) for x in field['refs'])
                    if field['state']=='confirmed' and (not field.get('actor_ref') or not field.get('confirmation_ref') or not support or problems):
                        raise ContractError('stakeholder confirmation requires current local evidence')
            plan_by_opp[oid]=p

    linked=defaultdict(lambda:defaultdict(list))
    for typ in ('window','validation','capital_conversion'):
        for r in by_type[typ]:linked[r['opportunity_ref']['id']][typ].append(r)
    dossiers=[]
    for r in by_type['opportunity']:
        oid=r['id']; deps=linked[oid]; defects=issues([ref(r)])
        roles={name:{'state':'unknown','question':q} for name,q in cfg['roles'].items()}
        ownership={name:{'state':'unknown','question':q} for name,q in cfg['ownership'].items()}
        p=plan_by_opp.get(oid)
        if p:
            for name,field in p['roles'].items():roles[name].update(field)
            for name,field in p['ownership'].items():ownership[name].update(field)
        ds=[universe[key(x)] for x in r['demand_refs']];cs=[universe[key(x)] for x in r['capability_refs']]
        windows=[]
        for w in deps['window']:
            cond=[condition(x) for x in w['conditions']]
            dated=(w['observed_on']<=as_of and (w['expected_start'] is None or w['expected_start']<=as_of) and (w['expected_end'] is None or as_of<=w['expected_end']))
            gap=[x['name'] for x in cond if x['review_state']!='met']
            w_issues=issues([ref(w)])
            eligible=(w['status'] in {'open','captured'} and bool(w.get('confirmation_ref')) and dated and not gap and not w_issues and explicit_confirmation(r))
            windows.append({'ref':ref(w),'title':w['title'],'recorded_status':w['status'],'review_state':
                            'recorded-open-conditions-met' if eligible else 'review-required' if w['status'] in {'open','captured'} else 'not-open',
                            'within_recorded_dates':dated,'conditions':cond,'missing_conditions':gap,'issues':w_issues,
                            'signals':w['signals'],'observed_on':w['observed_on'],'expected_start':w['expected_start'],
                            'expected_end':w['expected_end'],'next_action':w['next_action']})
        validations=[{'ref':ref(v),'environment':v['environment'],'status':v['status'],'plan':v['plan'],'baseline':v['baseline'],
                      'criteria':v['criteria'],'result':v.get('result'),'hypothesis_refs':v['hypothesis_refs'],
                      'recorded_authorization':bool(v.get('authorization_ref')),'issues':issues([ref(v)])} for v in deps['validation']]
        completed=[v for v in validations if v['status']=='completed' and v['result'] and v['recorded_authorization'] and not v['issues']]
        caps=[{'ref':ref(v),'from_type':v['from_type'],'to_type':v['to_type'],'stage':v['capital_stage'],'status':v['status'],
               'description':v['description'],'evidence_refs':v['evidence_refs'],'recorded_confirmation':bool(v.get('confirmation_ref')),
               'issues':issues([ref(v)])} for v in deps['capital_conversion']]
        decisions=[{'ref':ref(v),'status':v['status'],'options':v['options'],'rationale':v['rationale'],
                    'effective_on':v['effective_on'],'recorded_confirmation':explicit_confirmation(v)} for v in by_type['decision']
                   if any(x['id']==oid for x in v['subject_refs'])]
        gaps=[condition(x) for x in r['missing_conditions']]
        # Gate predicates are evidence availability checks, not an automatic
        # decision to invest, progress or stop. Human assessment of outcomes
        # (including adverse completed experiments) is still required.
        tests={
            'evidence':bool(r['evidence_refs']) and not defects,
            'demand':bool(ds) and all(confirmed(d) for d in ds),
            'capability':bool(cs) and all(confirmed(v) for v in cs),
            'sponsor':explicit_confirmation(r),
            'window':any(w['review_state']=='recorded-open-conditions-met' for w in windows),
            'conditions':bool(gaps) and all(g['review_state']=='met' for g in gaps),
            'validation-plan':any(v['recorded_authorization'] and v['status'] in {'authorized','running','completed'} and not v['issues'] for v in validations),
            'validation-result':bool(completed),
            'repeatability':len({v['environment'] for v in completed})>=2,
            'ownership':all(v['state']=='confirmed' for v in ownership.values()),
            'stakeholders':all(v['state']=='confirmed' for v in roles.values()),
            'sustaining-capital':any(v['stage']=='sustaining' and v['status'] in {'acquired','realized'} and v['recorded_confirmation'] and not v['issues'] for v in caps),
            'decision-record':any(v['recorded_confirmation'] for v in decisions),
        }
        gates=[{'id':g,'question':cfg['checks'][g],'state':'recorded-evidence-present' if tests[g] else 'review-required'}
               for g in cfg['phases'][r['phase']]['checks']]
        # Do not infer that a policy is irrelevant from absence of an explicit link.
        related={r['id']}|{i for i,_ in ancestors(r,universe)}
        for typ in ('window','validation','capital_conversion'):
            for v in deps[typ]:related|={i for i,_ in ancestors(v,universe)}
        if p:
            for group in ('roles','ownership'):
                for field in p[group].values():
                    for x in field['refs']:related|={x['id']}|{i for i,_ in ancestors(universe[key(x)],universe)}
        effects=[dict(ch,scope='explicit-reference' if ch['id'] in related else 'applicability-unassessed') for ch in changes]
        public_keys=ancestors(r,universe) & c.keys()
        public_sources=[{'ref':ref(c[k]),'title':c[k]['title'],'url':c[k]['url'],'publisher':c[k]['publisher'],
                         'published_on':c[k]['published_on'],'status':c[k]['status']}
                        for k in sorted(public_keys) if c[k]['type']=='source']
        dossiers.append({'ref':ref(r),'title':r['title'],'recorded_status':r['status'],'phase':r['phase'],
                         'phase_objective':cfg['phases'][r['phase']]['objective'],'statement':r['statement'],
                         'recorded_owner_ref':r.get('owner_ref'),'recorded_confirmation':explicit_confirmation(r),
                         'demand':[{'ref':ref(d),'title':d['title'],'problem':d['problem'],'status':d['status'],'recorded_confirmed':confirmed(d)} for d in ds],
                         'capability':[{'ref':ref(v),'title':v['title'],'description':v['description'],'availability':v['availability'],'constraints':v['constraints'],'status':v['status'],'recorded_confirmed':confirmed(v)} for v in cs],
                         'evidence_refs':r['evidence_refs'],'public_sources':public_sources,'issues':defects,'gates':gates,'conditions':gaps,'windows':windows,
                         'validations':validations,'capital_conversions':caps,'decisions':decisions,'roles':roles,'ownership':ownership,
                         'policy_review':effects,'exit_options':r['exit_options'],'next_action':r['next_action'],
                         'review_state':'human-review-required','phase_transition':None})
    # All capital entries counted, but a total count is not the amount of capital.
    # Unlinked historical entries remain visible through their parent ID.
    capital_counts=Counter((r['capital_stage'],r['status']) for r in by_type['capital_conversion'])
    return {'schema_version':'1.0','as_of':as_of,'previous':previous,'core_snapshot_digest':digest(c),'overlay_snapshot_digest':digest(o),
            'stakeholder_plan_digest':digest({(p['opportunity_ref']['id'],p['opportunity_ref']['revision']):p for p in plans['opportunities']}) if plans is not None else None,
            'review_config_digest':sha(canonical(cfg)), 'stakeholder_contract_digest':sha(canonical(read_json(PLAN_SCHEMA))),
            'notice':'提案と記録状態のレビュー。実需・資本額・協業・承認の独立検証や自動意思決定ではない。',
            'counts':{'core_records':len(c),'overlay_records':len(o),'opportunities':len(dossiers),'connection_hypotheses':len(matches),
                      'confirmed_demands_recorded':sum(confirmed(r) for r in by_type['demand']),
                      'confirmed_capabilities_recorded':sum(confirmed(r) for r in by_type['capability']),
                      'phases':dict(sorted(Counter(r['phase'] for r in dossiers).items())),
                      'validation_environments':dict(sorted(Counter(r['environment'] for r in by_type['validation']).items()))},
            'capital_status_counts':[{'stage':s,'status':t,'records':n} for (s,t),n in sorted(capital_counts.items())],
            'effective_policies':[{'ref':ref(r),'title':r['title'],'summary':r['summary'],'focus_domains':r['focus_domains'],'constraints':r['constraints']} for _,r in sorted(policies.items())],
            'policy_changes':changes,'matches':matches,'dossiers':dossiers,'warnings':warnings}


def plain(value):
    """Escape data for a review-only Markdown representation (no raw HTML/links)."""
    s=str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    for c in '\\`*_{}[]()#!|':s=s.replace(c,'\\'+c)
    return ' '.join(s.split())


def reftext(refs):return ', '.join(f"{r['id']}.v{r['revision']}" for r in refs) or 'なし'


def write_reports(report,out,demo):
    label='架空の組織データによる実証 / 実在の案件・合意・資本ではない' if demo else '承認済み環境内限定 / 機密を含む可能性あり / 再配布禁止'
    report['mode']='synthetic-overlay-demo' if demo else 'local-overlay-review'
    report['handling']=label
    write_json(out/'portfolio.json',report,exclusive=True)
    header=f"> {label}\n> 観測日 {report['as_of']}。人によるレビューが必要。\n"
    rows=['# BizDev Portfolio',header,f"Core {report['counts']['core_records']} records / Overlay {report['counts']['overlay_records']} revisions / Opportunity {report['counts']['opportunities']} / 接続仮説 {report['counts']['connection_hypotheses']}",
          '## フェーズ別の機会と未充足条件']
    for d in report['dossiers']:
        rid=d['ref']['id'];rows.append(f"- [{plain(d['title'])}](dossiers/{rid}.md) — {plain(d['phase'])} / 未確認チェック {sum(g['state']=='review-required' for g in d['gates'])} / {plain(d['review_state'])}")
    rows+=['## 需要と能力の接続仮説（協業・実需要を保証しない）']
    rows += [f"- {reftext([m['demand_ref']])} × {reftext([m['capability_ref']])} / 共通する語彙 {reftext(m['shared_entity_refs'])} / {plain(m['state'])}" for m in report['matches']] or ['- 接続候補なし。']
    rows+=['## 検証機会の分布（記録件数）']
    rows += [f"- {plain(k)}: {v}件" for k,v in report['counts']['validation_environments'].items()] or ['- 検証記録なし。']
    rows+=['## 方針の変更（適用の有無は担当者が確認）']
    rows += [f"- {plain(p['id'])} — {plain(p['change'])} / 追加領域: {plain(', '.join(p['focus_added']) or 'なし')} / 追加制約: {plain(', '.join(p['constraints_added']) or 'なし')} / 削除領域: {plain(', '.join(p['focus_removed']) or 'なし')} / 削除制約: {plain(', '.join(p['constraints_removed']) or 'なし')}" for p in report['policy_changes']] or ['- 比較期間に変更なし、または比較未指定。']
    rows+=['## 資本転換の記録件数（資本額・実現価値ではない）']
    rows += [f"- {plain(p['stage'])} / {plain(p['status'])}: {p['records']}件" for p in report['capital_status_counts']] or ['- なし']
    (out/'portfolio.md').write_text('\n\n'.join(rows)+'\n',encoding='utf-8')
    for d in report['dossiers']:
        rid=d['ref']['id'];target=out/'dossiers';target.mkdir(exist_ok=True)
        lines=['# '+plain(d['title']),header,f"{rid}.v{d['ref']['revision']} | {plain(d['phase'])} | {plain(d['recorded_status'])}",
               '## 事業仮説',plain(d['statement']),'## 現フェーズの目的',plain(d['phase_objective']),
               '## 需要・供給の接続']
        lines += [f"- 需要 {plain(x['title'])}: {plain(x['problem'])} / {plain(x['status'])} / {reftext([x['ref']])}" for x in d['demand']] or ['- 需要未登録']
        lines += [f"- 能力 {plain(x['title'])}: {plain(x['description'])} / {plain(x['availability'])} / {reftext([x['ref']])}" for x in d['capability']] or ['- 能力未登録']
        lines+=['## 成立条件（証拠の有無。採否の判定ではない）']+[f"- {plain(g['question'])}: {plain(g['state'])}" for g in d['gates']]
        lines+=['## 窓と不足条件']
        for w in d['windows']:
            lines += [f"### {plain(w['title'])}",f"記録 {plain(w['recorded_status'])} / レビュー {plain(w['review_state'])}"]+[f"- {plain(c['name'])}: {plain(c['review_state'])} / {reftext(c['refs'])}" for c in w['conditions']]
        lines+=['## 検証計画と結果']
        for v in d['validations']:
            lines += [f"### {reftext([v['ref']])} / {plain(v['status'])}",f"計画: {plain(v['plan'])}",f"比較対象: {plain(v['baseline'])}",f"判定条件: {plain(v['criteria'])}",f"結果: {plain(v['result'] or '未実施')}"]
        lines+=['## 利害・オーナーシップ（合意は別途確認）']
        for field,values in [('役割',d['roles']),('責任',d['ownership'])]:
            for name,v in values.items():lines.append(f"- {field} {plain(name)}: {plain(v['state'])} / {plain(v.get('actor_ref') or '未特定')} / {plain(v['question'])} / {plain(v.get('details',''))}")
        lines+=['## 資本転換']+[f"- {plain(v['stage'])} / {plain(v['from_type'])} → {plain(v['to_type'])} / {plain(v['status'])}: {plain(v['description'])}" for v in d['capital_conversions']]
        lines+=['## 方針の影響・根拠',f"根拠: {reftext(d['evidence_refs'])}"]+[f"- {plain(p['id'])} / {plain(p['scope'])}" for p in d['policy_review']]+[f"- {plain(i['reason'])} {reftext([i])}" for i in d['issues']]
        lines+=['## 公開根拠資料']+[f"- {plain(v['title'])} / {plain(v['publisher'])} / {reftext([v['ref']])} / {plain(v['url'])}" for v in d['public_sources']]
        lines+=['## 出口と次の行動（提案）',plain(', '.join(d['exit_options'])),plain(d['next_action'])]
        (target/f'{rid}.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
        # A decision brief is a question-led draft, not a decision event.
        decision=['# Decision Brief / '+plain(d['title']),header,'## 判断事項',plain(d['phase_objective']),
                  '## 選択肢','現状維持・追加探索・追加検証・休眠/撤退。適用する選択肢を担当者が比較する。',
                  '## 事前確認']+[f"- {plain(g['question'])}: {plain(g['state'])}" for g in d['gates']]+['## 根拠',reftext(d['evidence_refs']),'## 次の行動案',plain(d['next_action']),'## 決裁・費用・期限','担当者未確定の場合は未確認のまま。投資・移管は行わない。']
        briefs=out/'decision-briefs';briefs.mkdir(exist_ok=True)
        (briefs/f'{rid}.md').write_text('\n\n'.join(decision)+'\n',encoding='utf-8')
        # Reuse the same knowledge in an explanation kit; do not invent a contact.
        kits=out/'champion-kits';kits.mkdir(exist_ok=True)
        champion=d['roles']['champion']
        kit=['# Champion Kit / '+plain(d['title']),header,'## 5分の説明案','1. 問題仮説: '+plain(d['statement']),
             '2. 技術の接続候補: '+(' / '.join(plain(v['title']) for v in d['capability']) or '未確認'),
             '3. 検証すること: '+(' / '.join(plain(v['criteria']) for v in d['validations']) or '検証条件未定'),
             '4. 次の相談: '+plain(d['next_action']),'## FAQ・限界',
             '事業化済みか？ この資料だけでは判断できない。採用・安全性・投資・協業の保証ではない。',
             '推進者の確認状態: '+plain(champion['state']),'## 関連する根拠',reftext(d['evidence_refs'])]
        (kits/f'{rid}.md').write_text('\n\n'.join(kit)+'\n',encoding='utf-8')
        # Different organizational roles need distinct review materials; no
        # partner or approver is inferred from a title or public affiliation.
        gatekeeper=d['roles']['gatekeeper']
        governance=['# Governance Brief / '+plain(d['title']),header,'## 審査対象と目的',plain(d['statement']),
                    '## 制約・確認事項']
        governance += [f"- {plain(v['title'])}: {plain('; '.join(v['constraints']) or '未確認')}" for v in d['capability']]
        governance += ['- 安全・品質・情報分類・契約・知財・責任分界を担当者が確認する。',
                       '## 方針の影響']+[f"- {plain(v['id'])} / {plain(v['scope'])}" for v in d['policy_review']]
        governance += ['## 承認者と責任',f"承認者の確認状態: {plain(gatekeeper['state'])}",
                       f"責任主体の確認状態: {plain(d['ownership']['accountability']['state'])}",
                       '## 判定根拠',reftext(d['evidence_refs']), '審査・安全認証・承認の完了を意味しない。']
        briefs=out/'governance-briefs';briefs.mkdir(exist_ok=True)
        (briefs/f'{rid}.md').write_text('\n\n'.join(governance)+'\n',encoding='utf-8')
        partner=['# Partner Brief / '+plain(d['title']),header,'## 協業で検証する価値',plain(d['statement']),
                 '## 能力・制約の候補']+[f"- {plain(v['title'])}: {plain(v['availability'])} / {plain(v['status'])}" for v in d['capability']]
        partner+=['## 双方で確認すること','提供能力・検証先・費用・便益・供給条件・知財・責任分界。協業意思は直接確認する。',
                  '## 次の協議案',plain(d['next_action']),'## 根拠',reftext(d['evidence_refs']),
                  '内部用の協議案。外部送付用資料ではない。']
        briefs=out/'partner-briefs';briefs.mkdir(exist_ok=True)
        (briefs/f'{rid}.md').write_text('\n\n'.join(partner)+'\n',encoding='utf-8')



def separate(path, other):
    a,b=path.resolve(),other.resolve()
    return not (a.is_relative_to(b) or b.is_relative_to(a))



def demo_core(records):
    """Resolve the immutable public reference snapshot; later revisions do not
    make the synthetic demo and its tests depend on future Core growth."""
    pin=read_json(ROOT/'examples/bizdev/core-snapshot.json')
    keys=set()
    for rid in pin['run_ids']:
        receipt=read_json(ROOT/'runs'/rid/'receipt.json')
        if receipt['run_id']!=rid:raise ContractError('demo receipt identity mismatch')
        keys.update(key(x) for x in receipt['added'])
    if not keys<=records.keys():raise ContractError('pinned demo Core reference missing')
    selected={k:records[k] for k in keys}
    if len(selected)!=pin['record_count'] or digest(selected)!=pin['snapshot_digest']:
        raise ContractError('pinned demo Core snapshot mismatch')
    return selected

def run(*, core, overlay, plans_path, out, as_of, previous, demo=False, local=False):
    if demo==local:raise ContractError('select exactly one of --demo or --local-overlay')
    if out.exists() or out.is_symlink():raise ContractError('use a new output directory')
    if not separate(out,core) or not separate(out,overlay) or not separate(core,overlay):raise ContractError('input/output directories must be disjoint')
    if demo:
        if overlay.resolve()!=DEMO.resolve() or plans_path is None or plans_path.resolve()!=DEMO_PLAN.resolve():raise ContractError('demo accepts bundled fictional fixtures only')
    else:
        if not separate(overlay,ROOT) or not separate(out,ROOT) or (plans_path and not separate(plans_path,ROOT)):
            raise ContractError('local organization data and output must be outside this repository')
        if plans_path and (not separate(plans_path,core) or not separate(plans_path,out) or not separate(plans_path,overlay)):
            raise ContractError('stakeholder plan must be a separate file')
    if plans_path and plans_path.is_symlink():raise ContractError('symlinked stakeholder plan prohibited')
    core_records=read_store(core)
    if demo:core_records=demo_core(core_records)
    report=inspect(core_records,read_store(overlay),as_of=as_of,previous=previous,plans=read_json(plans_path) if plans_path else None)
    out.mkdir(parents=True,exist_ok=False,mode=0o700)
    write_reports(report,out,demo)
    return {'mode':report['mode'],'as_of':as_of,'status':'review-only','counts':report['counts']}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group(required=True);modes.add_argument('--demo',action='store_true');modes.add_argument('--local-overlay',action='store_true',help='only run in an explicitly approved local environment')
    p.add_argument('--core',type=Path,default=CORE);p.add_argument('--overlay',type=Path);p.add_argument('--stakeholder-plan',type=Path)
    p.add_argument('--as-of',required=True);p.add_argument('--previous');p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(argv)
    if a.demo and (a.overlay or a.stakeholder_plan):p.error('demo fixtures are fixed')
    if a.local_overlay and not a.overlay:p.error('--overlay required')
    try:
        result=run(core=a.core,overlay=DEMO if a.demo else a.overlay,plans_path=DEMO_PLAN if a.demo else a.stakeholder_plan,
                   out=a.out,as_of=a.as_of,previous=a.previous,demo=a.demo,local=a.local_overlay)
    except (ContractError,ValueError,KeyError,TypeError,OSError) as ex:
        # Avoid disclosing internal IDs or record text through stdout/stderr.
        print(f'ERROR: {ex}' if a.demo else 'ERROR: local overlay review failed; inspect inputs in the approved environment.',file=sys.stderr)
        return 1
    print(json.dumps(result,ensure_ascii=False));return 0


if __name__=='__main__':raise SystemExit(main())
