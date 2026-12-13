# GitHub Pages distribution

## Scope
This is a public distribution path, not a private preview host.
The repository is public by owner decision (2026-12-13). Repository source, Core records including drafts, and CI artifacts are therefore readable by anyone; the Pages site is still the only curated distribution and stays approved-only. Never commit organization overlay, CRM data or confidential material to this repository. Do not publish preview builds to Pages.

- Root: approved current Product records and the allowed exact-revision evidence closure only.
- `/demo/`: existing explicitly synthetic demo fixture only, visibly marked as fictional.
- No drafts from Core, unapproved Figure IR, organization overlay, private preview ZIP, repository source or raw store in the Pages artifact. No review state is changed.
- Manual workflow_dispatch on main only; no PR, schedule, or push-triggered publication. A human chooses to run the workflow.

## One-time setup
1. Open Settings → Pages in this repository.
2. Under Build and deployment, set Source to GitHub Actions. A public repository can use Pages on any GitHub plan.
3. In Actions → Publish Knowledge Experience, select Run workflow, branch main.
4. Confirm success of both build and deploy and open the URL reported by the github-pages environment. Root may have zero approved records. The demo link allows UI inspection without exposing actual draft knowledge.

## Local build
```bash
python -m observatory.pages --out build/pages
python -m http.server 8000 --directory build/pages
```

Root uses the existing approved-only experience renderer. The builder compares both embedded JSON payloads against the exact permitted records and verifies the output file allowlist. The demo does not use Core. CI verifies draft exclusion, approved closure, and file boundary.

## Release policy
For public knowledge release, obtain the separate human review and approval required by the existing Product/Figure contracts and rerun Pages. Do not relax release selection or promote drafts solely to populate a website. Privately viewing the full archive remains a distinct operation.
