# Knowledge Products / Edition contract v0.6

## Responsibility
Knowledge IR is authoritative; Product is a dated, versioned view. Research and Editorial rules govern meaning; Profile describes reader and purpose; `config/edition-contracts.json` defines a minimum machine-checkable shape; `observatory.editions` checks new Core drafts at ingest. Figure rules and tokens remain independent. No schema change for historical records. A budget-holder is a role, not a literacy level.

| Profile | Unit | Default cadence | Outcome | Body budget (chars) |
|---|---|---|---|---:|
| brief | period/change | daily/weekly | identify changes and follow-up | 600 |
| academy | concept | weekly/monthly | explain concept and test understanding | 4500 |
| research | research question | weekly/monthly | compare method and reproduce | 10000 |
| executive | decision | monthly | choose investigation/investment conditions | 4500 |
| business | opportunity | weekly/monthly | form testable proposition | 4500 |
| daily-standard | period | daily | explain change and limits | 4500 |

The full edition uses stable Japanese headings and required block kinds; use the single limited-evidence section only if the evidence is actually insufficient, with scope and limits. Required action refs preserve traceability. Character budgets count text only; figure caps prevent visual clutter. No arbitrary completion score: structural validation is not semantic review, reading comprehension, source truth, actual customer demand or decision approval. Profiles without a structural contract still use prior schema and rules.

## Special issue demonstration
Topic: 人間の経験から身体知能・実機評価・運用へ (2026-02-01 to 2026-12-13 retrospective). Use `regenerate` pipeline with explicitly selected period/as_of. Five new unapproved Products share existing verified Claims and selected Figures, plus purpose-specific conceptual Figures. No new external observations or internal records. Existing hypotheses remain proposed. The example is editorial reuse rather than new research, a new calendar report, or a financial recommendation. Each product has an actual manifest and receipt. Directly compare the five products using their referenced sources, not by counting characters. Keep the release on a reviewable PR; no publishing until separately approved.

## Quality and acceptance
1. Core ingest enforces required ordered headings, block kinds, figure and text budgets, and evidence refs for actions; store validates refs and fact status. Reject trivially identical full text across different profiles in one bundle.
2. Preserve old records and replay receipts. Contracts are pinned in manifest config_files. Limited-evidence mode does not generate synthetic news or figures.
3. Render draft preview; verify all five profiles, cite sources, and inspect figure layout. Human review covers simplification, evaluation conditions, investment assumptions, and next actions.
4. Scheduled daily/weekly/monthly consume current rules from pinned main; no change of schedule or publication permissions. Workflow CI verifies regenerated catalog, intake audit and general store. An initial raw intake deliberately fails CI; successful worker materialization must be followed by normal CI on ready-for-review before a production merge. Closed test PRs may have cancelled/no-job runs; do not infer acceptance from them.
