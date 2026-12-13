#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
repo="${1:-yamaguchiyoshito/physical-ai-observatory}"
[[ "$repo" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$ ]] || { echo 'Invalid owner/repo' >&2; exit 1; }
command -v gh >/dev/null || { echo 'Install GitHub CLI and run gh auth login first.' >&2; exit 1; }
gh auth status >/dev/null
login="$(gh api user --jq .login)"
[[ "${repo%%/*}" == "$login" ]] || { echo "Authenticated user $login is not the requested owner." >&2; exit 1; }
if gh repo view "$repo" >/dev/null 2>&1; then echo 'Repository exists; refusing to overwrite.' >&2; exit 1; fi
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  [[ "$(git rev-parse --show-toplevel)" == "$PWD" ]] || { echo 'Nested in another git repo; stop.' >&2; exit 1; }
  [[ -z "$(git remote)" ]] || { echo 'Remote already configured; stop.' >&2; exit 1; }
else
  git init -b main
fi
[[ "$(git branch --show-current)" == main ]] || { echo 'Expected main branch.' >&2; exit 1; }
# Only stage project paths, not arbitrary files or machine configuration.
python -m observatory validate
python -m pytest -q
git add README.md AGENTS.md CHANGELOG.md pyproject.toml .gitignore .github config constitution contracts data design docs extensions examples observatory pipelines profiles rules runs scripts skills sources tests
if ! git diff --cached --quiet; then git commit -m 'Initialize Physical AI Observatory foundation'; fi
gh repo create "$repo" --private --source=. --remote=origin --push
