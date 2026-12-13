"""Trusted-main GitHub issue_comment worker. The PR head is *data*, never code."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from observatory.intake import branch_name, packet_path, materialize, check_intakes, MAX_PACKET_BYTES
from observatory.catalog import build_catalog
from observatory.store import ContractError, read_json

BRANCH = re.compile(r'observatory/intake/(daily|weekly|monthly|daily-backfill|daily-backfill-batch)/(\d{4}-\d{2}-\d{2})/([a-f0-9]{12})')
SHA = re.compile(r'[a-f0-9]{40}')


def git(*args, **kwargs):
    return subprocess.check_output(['git', *args], text=True, **kwargs).strip()


def gh(*args):
    return json.loads(subprocess.check_output(['gh', 'api', *args], text=True))


def allowed_submission(base, head, branch):
    """Check a data-only diff, including mode and the deterministic packet path."""
    m = BRANCH.fullmatch(branch)
    if not m or not SHA.fullmatch(base) or not SHA.fullmatch(head) or m[3] != base[:12]:
        raise ContractError('unsupported intake branch or stale base')
    path = f'intake/{m[1]}/{m[2]}/{m[3]}.json'
    subprocess.run(['git','merge-base','--is-ancestor',base,head],check=True)
    if git('diff','--name-status','--no-renames',base,head) != 'A\t'+path:
        raise ContractError('intake branch must add exactly one packet and no executable files')
    entry = git('ls-tree',head,'--',path)
    if not entry.startswith('100644 blob ') or not entry.endswith('\t'+path):
        raise ContractError('packet is not a regular data file')
    if int(git('cat-file','-s',head+':'+path)) > MAX_PACKET_BYTES:
        raise ContractError('intake packet exceeds size limit')
    return path


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    repo = os.environ['GITHUB_REPOSITORY']
    owner = repo.split('/')[0]
    if os.environ['GITHUB_EVENT_NAME'] != 'issue_comment' or not event.get('issue', {}).get('pull_request'):
        raise ContractError('only a PR comment can initiate intake')
    comment = event['comment']
    if (comment['body'].strip() != '/observatory materialize' or
            comment['user']['login'].casefold() != owner.casefold() or
            comment.get('author_association') != 'OWNER'):
        raise ContractError('owner authorization missing')
    n = int(event['issue']['number'])
    pr = gh(f'repos/{repo}/pulls/{n}')
    if (pr['state'] != 'open' or not pr['draft'] or pr['base']['ref'] != 'main' or
            pr['head']['repo']['full_name'] != repo or pr['user']['login'].casefold() != owner.casefold()):
        raise ContractError('only owner-created same-repo draft PRs targeting main are accepted')
    base, head, branch = git('rev-parse','HEAD'), pr['head']['sha'], pr['head']['ref']
    if not BRANCH.fullmatch(branch) or not SHA.fullmatch(head):
        raise ContractError('invalid intake branch')
    if pr['base']['sha'] != base or git('ls-remote','origin','refs/heads/main').split()[0] != base:
        raise ContractError('main moved; regenerate packet')
    # Fetch by PR ref, then pin the returned object. Never checkout the PR.
    git('fetch','--no-tags','origin',f'refs/pull/{n}/head')
    if git('rev-parse','FETCH_HEAD') != head:
        raise ContractError('PR head changed')
    path = allowed_submission(base, head, branch)
    if git('status','--porcelain'):
        raise ContractError('trusted checkout is not clean')
    with tempfile.TemporaryDirectory(prefix='observatory-intake-') as tmp:
        packet_file = Path(tmp)/'packet.json'
        packet_file.write_bytes(subprocess.check_output(['git','show',head+':'+path]))
        packet = read_json(packet_file)
        if packet_path(packet).as_posix() != path or branch_name(packet) != branch:
            raise ContractError('packet period/path mismatch')
        result = materialize(packet_file,expected_base=base,preview=Path('build/intake-preview'))
        # Build tree from trusted main plus explicitly allowed outputs. No PR code.
        dest=Path(path);dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            if dest.read_bytes() != packet_file.read_bytes():
                raise ContractError('materialized packet bytes differ from submitted data')
        else:
            dest.write_bytes(packet_file.read_bytes())
        run_ids=result.get('run_ids') or [result['run_id']]
        allowed_packets=set(result.get('packet_paths', [path]))
        if result.get('batch_receipt_path'):
            allowed_packets.add(result['batch_receipt_path'])
        run_paths=[f'runs/{run_id}' for run_id in run_ids]
        run_label=', '.join(run_ids)
        check_intakes()
        build_catalog()
        build_catalog(check=True)
        git('add','--',*sorted(allowed_packets),'data/core',*run_paths,'catalog')
        changes = git('diff','--cached','--name-status','--no-renames').splitlines()
        for change in changes:
            state, name = change.split('\t',1)
            if name.startswith('catalog/') and state in {'A','M','D'}:continue
            if state != 'A' or not (name in allowed_packets or name.startswith('data/core/') or
                                    any(name.startswith(p+'/') for p in run_paths)):
                raise ContractError('unexpected change in materialized tree')
        if git('ls-remote','origin','refs/heads/main').split()[0] != base:
            raise ContractError('main advanced during materialization; regenerate')
        tree = git('write-tree')
        git('config','user.name','physical-ai-observatory[bot]')
        git('config','user.email','41898282+github-actions[bot]@users.noreply.github.com')
        commit = git('commit-tree',tree,'-p',head,'-m',f'knowledge: materialize {run_label}')
        # Non-forced fast-forward. A concurrent change to the branch is a failure.
        git('push','origin',f'{commit}:refs/heads/{branch}')
        output={'state':'materialized-review-required','pr':n,'commit':commit,**result}
        print(json.dumps(output,ensure_ascii=False))
        # The built-in GITHUB_TOKEN push may not trigger the normal PR workflow.
        # Attach the result to the exact generated commit; do not mark the draft ready.
        subprocess.run(['gh','api',f'repos/{repo}/statuses/{commit}',
                        '-f','state=success','-f','context=observatory/materialized',
                        '-f','description=Trusted-main validation; human review required',
                        '-f',f'target_url=https://github.com/{repo}/actions/runs/{os.environ["GITHUB_RUN_ID"]}'],check=True)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
                f.write(f'## Materialized candidate\n\nPR #{n}, `{run_label}`, {result["added"]} new records. Human review required. No publication.\n')


if __name__=='__main__':main()
