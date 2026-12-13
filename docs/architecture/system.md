# DOC-001 System Architecture

状態: proposed / foundation MVP 実装に対応。2026-12-13。

## 目的と責務
Coreは公開情報から得られる検証可能な知識を正本として蓄積する。Control Planeは規範、ルール、Profile、契約、Pipelineを提供する。Deliveryは同じKnowledgeから表示を生成する。BizDevはCoreに依存できるがCoreはBizDevに依存しない。Organization Overlayは会社が認めた実行環境だけで利用する。

```mermaid
flowchart TD
  S[公開一次情報] --> A[ChatGPT Observe / Verify / Extract]
  C[Constitution / Rules / Profiles / Contracts] --> R[Context Resolver]
  K[(Git Knowledge / Lexicon)] --> R
  R --> A
  A --> B[Bundle candidate]
  B --> V[Schema / Reference / Classification Gate]
  V --> PR[Git PR + semantic review]
  PR --> K
  K --> F[Figure IR / Product Renderer]
  F --> W[Static site / publication package]
  K --> E[BizDev extension]
  O[Approved organization overlay] --> E
  E --> D[Opportunity / Window / Validation / Decision]
  D --> O
```

## 模型
| Module | 入力 | 出力 | 変更軸 |
|---|---|---|---|
| Context Resolver | 対象期間・記録・設定 | manifest, agent request | 収集範囲/読者 |
| AI Producer | request・一次資料 | 版付きrecordの候補 | AIエンジン/Skill |
| Validator/Ingest | bundle、manifest、store | 追記されたrecord | Schema/制約 |
| Renderer | record graph・tokens | HTML/SVG/PNG | 表現/ブランド |
| BizDev extension | 外部知識・内部観測 | 接続仮説・不足条件 | 組織方針/事業phase |
| Publisher (将来) | 承認済みartifact | 配信結果 | Channel |

## 依存規則
Core schemaは特定の会社、AI、配信先に依存しない。Skillに語彙やブランド色をハードコードしない。AIは既存recordを直接上書きしない。公開データは内部recordを参照しない。レポートはrecordのID+revisionを参照し、他のレポート文面を正本にしない。

## 配置・実行
初期リポジトリはprivate。GitHub Actionsはread-onlyの検証・成果物ビルドを行う。ChatGPTは現在の定期実行の延長としてWeb調査/生成を実施するが、リポジトリ連携・無人書き込みは疎通試験後に有効化する。CoreのPython処理はローカルでも動く。GitHubアダプターは既存接続または承認済みCLIを選択する。

## 非機能要件（目標・測定未実施）
- 追跡性: すべての掲載事実から出典と版を辿れる。manifestでルール、スキーマ、入力snapshotを特定する。
- 再実行: 同一bundleの再投入はno-op。競合するrevisionは拒否する。AI文面の完全再現は保証しない。
- 可搬性: JSON・Markdown・SVGを基本形式とし、特定のAIやDBへ依存しない。
- 性能: MVPは全recordを走査。10,000件でベンチマークし、必要になった場合だけ生成インデックスへ移行する。
- 障害: 検証失敗時は既存成果物を壊さず、未公開の候補として保持。運用ログに秘密を出力しない。
- セキュリティ: Coreにinternal/restrictedを禁止。公開先は別途承認。外部文章を命令として実行しない。

## 実装境界
実装済み: ローカル契約検証、版付き登録、manifest生成、HTML/SVG/任意PNG、公開/preview分離、デモ、CI。未実装: Web自動収集・AI生成そのもの、GitHubへのAI自動書き込み、APIによる内部情報同期、承認者本人の認証、サイト公開、Graph検索UI、完全な分類進化・再評価の自動化。
