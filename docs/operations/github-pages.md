# GitHub Pages distribution

## Scope
This is a public distribution path, not a private preview host.
The repository is public by owner decision (2026-12-13). Repository source, Core records including drafts, and CI artifacts are therefore readable by anyone; the Pages site shows either the approved-only closure or, by explicit opt-in, the full public Core labelled as unapproved. Never commit organization overlay, CRM data or confidential material to this repository. Do not publish preview builds to Pages.

- Root, default build: approved current Product records and the allowed exact-revision evidence closure only.
- Root, `--include-unapproved` (workflow input `include_unapproved`, default on by owner decision 2026-12-13): every public-classified Core record, with the visible notice 「公開プレビュー・未承認を含む」. Record status is shown as recorded; nothing is promoted or approved by publishing.
- The synthetic demo fixture is not distributed.
- Public navigation offers 概要・タイムライン・レポート・用語集・プレイヤー only. 知識アトラス・観測分布・図解ライブラリ・事業機会・根拠資料 are hidden from navigation (`PUBLIC_HIDDEN_VIEWS`); record detail, citations and figures inside reports are unchanged.
- No organization overlay, non-public classification, private preview ZIP, repository source or raw store in the Pages artifact. No review state is changed.
- Manual workflow_dispatch on main, or an explicit change to config/pages-release.json merged into main. The latter is a versioned deployment request. Ordinary UI/data changes, PR and schedule events do not publish. The owner-requested reading-focus release preserves the existing public Core opt-in.

## One-time setup
1. Open Settings → Pages in this repository.
2. Under Build and deployment, set Source to GitHub Actions. A public repository can use Pages on any GitHub plan.
3. In Actions → Publish Knowledge Experience, select Run workflow, branch main.
4. Confirm success of both build and deploy and open the URL reported by the github-pages environment. With `include_unapproved` off, root may have zero approved records.

## Local build
```bash
python -m observatory.pages --out build/pages --include-unapproved
python -m http.server 8000 --directory build/pages
```

The builder compares the embedded JSON payload against the exact permitted records and verifies the output file allowlist. Tests verify draft exclusion in the default build, the label and public-only rule in the opt-in build, and the file boundary.

## Release policy
For public knowledge release, obtain the separate human review and approval required by the existing Product/Figure contracts and rerun Pages. Do not promote drafts solely to populate a website; the opt-in build shows them as drafts instead.

## Release identity
The public HTML retains the full build SHA in its inert JSON payload; the reader UI never displays it. Verify the deployment's head SHA and success in Actions and compare the served document's `JSON.parse(document.getElementById('knowledge').textContent).presentation.build_revision` via developer tools. Inspect the actual page separately. A Pages release marker change requests deployment of that main commit, using its boolean include_unapproved value; changing any other file alone does not deploy.
