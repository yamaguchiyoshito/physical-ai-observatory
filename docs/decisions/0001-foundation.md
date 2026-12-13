# ADR-001–015 Foundation decisions

Status: proposed (実装初期値。社内承認を意味しない)

| ADR | Decision | Rationale / Trade-off |
|---|---|---|
| 001 | 独立private repo / modular monorepo | 小規模導入、公開範囲を後で分割可能 |
| 002 | Knowledge records as canonical source | レポートと正本を分離。IDと版の管理が必要 |
| 003 | Immutable revision references | 過去の根拠と訂正範囲を追跡。容量増加 |
| 004 | Core/Organization Overlay分離 | 機密境界。社内実行基盤は別途必要 |
| 005 | Rule/Profile/Skill/Pipelineを分離 | 変更局所化。契約維持のコスト |
| 006 | Figure IR + renderer | 再利用。任意図には段階拡張が必要 |
| 007 | Living Lexicon typed entities/relations | 動的語彙。曖昧な候補をレビュー |
| 008 | Human gates on semantics/approval | 誤情報・越権防止。完全無人化を後回し |
| 009 | Manifest hash snapshot | 再現可能な入力条件。非決定的AI出力は保持 |
| 010 | Python CLI + JSON Schema | 可搬性/小さな実装。大規模検索は後で最適化 |
| 011 | GitHub Actions read-only | 初期CI/準備だけ。外部書込は別Adapter |
| 012 | BizDev optional extension | 需要・資源・窓・phaseを扱い、Coreへの逆依存禁止 |
| 013 | Evidence-led audience views | 同一事実を複数読者へ。要素の単純化を明示 |
| 014 | No automatic publication | PR/承認済み環境を前提。配信先は未設定 |
| 015 | Backfill quarantine | 過去会話を確認済み事実として扱わない |
