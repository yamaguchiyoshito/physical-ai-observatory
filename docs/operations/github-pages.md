# GitHub Pages distribution

## Scope
This is a public distribution path, not a private preview host.
The personal repository remains private. Pages from a private personal repository may be publicly readable; repository visibility is not site access control. Do not publish private preview artifacts.

- Root: approved current Product records and the allowed exact-revision evidence closure only.
- `/demo/`: existing explicitly synthetic demo fixture only, visibly marked as fictional.
- No drafts from Core, unapproved Figure IR, organization overlay, private preview ZIP, repository source or raw store in the Pages artifact. No review state is changed.
- Manual workflow_dispatch on main only; no PR, schedule, or push-triggered publication. A human chooses to run the workflow. No repository visibility change.

## One-time setup
1. Open Settings → Pages in this repository.
2. Under Build and deployment, set Source to GitHub Actions. Do not change repository visibility. A private personal repository needs a GitHub plan that supports Pages.
3. In Actions → Publish Knowledge Experience, select Run workflow, branch main.
4. Confirm success of both build and deploy and open the URL reported by the github-pages environment. Root may have zero approved records. The demo link allows UI inspection without exposing actual draft knowledge.

If Pages is not available on your plan, retain private preview artifacts; do not make the repository public as a workaround.

## Local build
```bash
python -m observatory.pages --out build/pages
python -m http.server 8000 --directory build/pages
```

Root uses the existing approved-only experience renderer. The builder compares both embedded JSON payloads against the exact permitted records and verifies the output file allowlist. The demo does not use Core. CI verifies draft exclusion, approved closure, and file boundary.

## Release policy
For public knowledge release, obtain the separate human review and approval required by the existing Product/Figure contracts and rerun Pages. Do not relax release selection or promote drafts solely to populate a website. Privately viewing the full archive remains a distinct operation.
