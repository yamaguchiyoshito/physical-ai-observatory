# Physical AI Observatory

Observe the world. Reveal its structure. Enable action.

外部技術の観測から知識の形成・認識伝播・事業成立条件の探索までを支援する、Gitベースの知識生産基盤。

**現在の状態: v0.7.0 / Knowledge Experience**。2026年1月〜12月13日の初期知識資産を収録。`examples/demo/` は架空の検証データ。リポジトリは公開（public）。社内機密情報・組織Overlay・CRMデータは格納しない。GitHub Pages配信は実データ（public分類のCore全体、未承認を含む旨を明示）。CRM連携は未有効化。定期実行の実績は運用記録を参照。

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

## Living Lexicon

```bash
python -m observatory lexicon --start 2026-12-01 --end 2026-12-13 --as-of 2026-12-13 --out build/lexicon
python -m observatory lexicon-lookup --term 'ＶＬＡ' --type technology --as-of 2026-12-13
python -m observatory lexicon-resolve --mentions incoming/mentions.json --as-of 2026-12-13 --recorded-at 2026-12-13T12:00:00+09:00 --out build/resolution.json
```

3行目は`contracts/schemas/lexicon-mentions.schema.json`準拠の根拠付き言及データがある場合の例。新規Sourceを同じbundleに含める場合は `--staged-sources` を使用できる。候補を生成するだけで正本は更新しない。`prepare` は全語彙索引・差分・観測計画も同梱する。Coreは戦略Overlayなしのため初期の検索候補30枠を既知21・探索9に再配分する。自動Web検索や自動公開は有効化しない。

## Automated Production

定期タスクは [GitHub連携プロトコル](docs/operations/automated-production.md) に従い、mainの `catalog/index.json` と規範を参照する。候補JSONのみをdraft PRで提出し、ownerの `/observatory materialize` コメントを起点にmainの検証コードが候補を正式なManifest・Bundle・Receipt・版付きrecordに変換する。変換後もdraft PRのまま、公開・マージは人が判断する。

```bash
python -m observatory.catalog --check
python -m observatory.intake --check
```

手動で正本を変更した場合は `python -m observatory.catalog` で派生索引を更新する。カタログは正本ではない。

## 設計書

- [全体設計](docs/architecture/system.md)
- [知識・語彙設計](docs/architecture/knowledge-and-lexicon.md)
- [Living Lexicon実装・観測範囲の発展](docs/architecture/living-lexicon.md)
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

## Knowledge Products
5種類の読者別編集契約と日次標準版を `config/edition-contracts.json` に定義。新規Core生成物はingest時に検証する。詳細は [Knowledge Products設計](docs/architecture/knowledge-products.md)。既存データの承認・公開は自動化しない。

## Knowledge Experience

正本から10種類の閲覧ビューと横断検索を生成する。生成済みサイトは書き込み・外部通信を行わず、インストール不要のHTMLとして閲覧できる。SVGはHTML内に同梱、PNGはオプションの別ファイル。既存の `render` は互換用に維持する。

```bash
python -m observatory experience --preview --png --out build/knowledge-experience
open build/knowledge-experience/index.html
```

`--preview` は未承認の候補を含む私的閲覧専用。`--preview` なしは承認済みレポートと厳密な参照閉包のみ。出力先は新規または空のディレクトリを指定する。GitHub Actions の `knowledge-experience-private-preview` artifact は未承認の候補を含む検証用で、公開リポジトリではGitHubログイン利用者が取得できる。Pagesへの公開は行わない。詳細: [Knowledge Experience設計](docs/architecture/knowledge-experience.md)。

## Design System / Quiet Intelligence

[設計規範](docs/design-system/README.md)を参照。Knowledge Experienceは共通トークンによる白・青・紫のシェル、4グループのナビ、最新観測と読者別入口、共通Fig配色へ移行。旧standalone rendererは互換用。精読と個別ビューの全面移行は後続。

## GitHub Pages（公開版）

[Pages運用手順](docs/operations/github-pages.md)。`Publish Knowledge Experience` はmainの手動実行のみ。既定入力 `include_unapproved` で未承認を含む実データを「公開プレビュー・未承認を含む」と明示して配信する（状態は変更しない）。オフにすると承認済みの参照閉包のみ。架空デモは配信しない。初回のみ Settings → Pages の Source を GitHub Actions に設定してから実行する。

## UI Design Rule

[UI Design Guide（Fig付き）](docs/design-system/ui-design-guide.md) / [AI・実装用規範 UI-01〜30](rules/ui-design.md)。
