# Physical AI Observatory

Observe the world. Reveal its structure. Enable action.

外部技術の観測から知識の形成・認識伝播・事業成立条件の探索までを支援する、Gitベースの知識生産基盤。

**現在の状態: v0.3.0 / Foundation MVP**。本番情報は空。`examples/demo/` は架空の検証データ。社内機密情報の格納・公開、AIの無人実行、GitHub Pages配信、CRM連携は未有効化。

## まず動かす

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test,render]'
pytest -q
python -m observatory validate
python -m observatory validate --store examples/demo/data --mode demo
python -m observatory prepare --period daily --start 2026-12-01 --end 2026-12-01 --as-of 2026-12-01 --store examples/demo/data --mode demo --out build/demo-request
python -m observatory render --store examples/demo/data --mode demo --out build/demo-site --preview --png
python -m http.server 8000 --directory build/demo-site
```

`http://localhost:8000/` で試読できる。PNGが不要なら `--png` を外す。Windowsでは仮想環境の有効化方法を変更する。

## 運用の入口

1. `prepare` は対象期間・規範・語彙・既存知識・スキーマを収集し、`manifest.json` と `agent-request.md` を作る。
2. ChatGPT/許可済みAIに依頼文と必要な資料を渡し、出典付きの `bundle.json` を生成する。実行時のAIモデル・バージョンも申告する。
3. `ingest` でスキーマ、参照、情報分類、スナップショットを検証し、ローカル作業ブランチへ追記。Gitで差分を確認しPRを作成する。
4. CIと人のレビューを通す。`render --preview` で候補を試読する。公開版は承認済みの生成物のみ対象。

```bash
python -m observatory ingest --manifest build/request/manifest.json --bundle incoming/bundle.json
python -m observatory render --out build/site --preview
```

`prepare` は情報源の候補を提示するだけで、ネットから事実を確認する処理ではない。ChatGPTのWeb調査が必要。`validate` は出典の真偽・研究の再現性・安全性を保証しない。

## 設計書

- [全体設計](docs/architecture/system.md)
- [知識・語彙設計](docs/architecture/knowledge-and-lexicon.md)
- [ルール・編集・ブランド・Fig設計](docs/architecture/editorial-and-figure.md)
- [組織方針・BizDev設計](docs/architecture/governance-and-bizdev.md)
- [処理・運用設計](docs/architecture/pipeline-and-operations.md)
- [品質・セキュリティ](docs/architecture/quality-and-security.md)
- [実装計画・受入条件](docs/roadmap/implementation.md)
- [ADR](docs/decisions/0001-foundation.md)
- [初期設定とGitHub移行](docs/operations/github-setup.md)
- [過去レポート移行](docs/operations/backfill.md)
- [ローカル検証記録](docs/operations/validation.md)

## 保存境界

`data/core/` は公開情報ベースの知識だけを置く（リポジトリを公開するという意味ではない）。`examples/demo/data/` は架空データ。`extensions/bizdev/` は汎用の契約・Skill・テンプレートのみ。会社固有データは承認済みの別ストレージ/リポジトリに置き、許可された実行環境でのみOverlayとして合成する。秘密・顧客名・未公開予算・個人情報を個人リポジトリへ置かない。
