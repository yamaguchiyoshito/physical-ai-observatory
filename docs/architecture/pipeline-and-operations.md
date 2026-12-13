# DOC-005 / 006 / 010 / 014 Production and Operations

## 実行単位
1. `prepare`: period/date range/as-of/modeを受け取り、対象期間のEvent、既存Entity、Rule/Profile/Skill、pipeline、schema digest、store digestを固定。生成時点から見た資料を明示。全入力の要約にせず、参照先を渡す。
2. AI: Webで調査→根拠確認→語彙抽出→新規record/改訂record→Fig IR→Productを生成。構造化bundleを返す。公式発表/論文優先。根拠なしは候補として保留。
3. `ingest`: schema、型付き参照、版の連続性、分類、manifest ID、snapshot、重複を検証。整合した場合のみ新規ファイルを一括作成。中断時はgit差分を確認し再実行。repoを直接書き換えるのは担当者の作業ブランチのみ。
4. CI: unit test、core validate、preview build、demo validate/render。意味的なレビューはPR上で人/AIが実施。reviewedの状態が証拠に基づくことを人が確認。
5. `render`: previewではdraftも表示し明示。非previewはapproved productのみ。出版承認はGit PR/環境権限で実施し、recordの文字列だけで認可しない。PagesやTeamsは別の明示的な設定が必要。

## 周期と編集
| 周期 | 主目的 | 生成物 |
|---|---|---|
| 日次（09:00 JST目安） | 新着・差分・候補語彙 | 標準日次/Brief、Event/Claim、Fig1〜3、候補Watchlist |
| 週次（金曜夕方目安、直近7日） | 関連・比較・概念形成 | Academy, Research, Brief, Business, Lexicon/Player更新、Dossier更新案 |
| 月次（翌月1日、前月全体） | 仮説・成熟度・資本配分 | Executive, Research, Business, Academy改訂、Semantic Change、Portfolio |
| 四半期（将来） | 資本配分・探索存続 | Capital Review/ロードマップ |
| イベント | 訂正・方針・窓・検証 | Impact/再評価/通知候補 |

`prepare_scheduled.py` はJSTで完了した期間を選ぶ。日次は前日0時〜24時のカレンダー日、既存のChatGPT日次は直近24h優先。重複は正規化されたEvent/SourceとID解決で除去する。週次は前日までの7日、月次は前月初〜末。スケジュール処理の遅延や欠落をrun履歴で発見し、対象期間指定で再処理する。

## Adapter契約
AI Adapter: `produce(request) -> bundle`。Storage Adapter: `read(ref,snapshot)`, `stage(bundle) -> PR draft`。Publication Adapter: `publish(approved_artifact, channel, auth_context) -> result`。MVPはCLIと手動ChatGPTを使用。GitHub接続の予約実行で書込が許可されない場合は、会社承認済みAPI実行基盤を別Adapterで接続する。ChatGPTのサブスクリプションとOpenAI API料金は別であり、自動的にAPI権限が得られるわけではない。

## 運用
`build/`は派生物でGit対象外。manifest、実行結果、PR URL、エラー分類を承認済みrun履歴に保持する。未完了runは再開し、エラー時に成功扱いしない。Gitの競合時は新snapshotでprepareし直す。定期のActionは初期状態でrepo変数によって停止。Actionはmanifest artifactを生成するだけでChatGPTタスクを起動しない。運用で二重実行を避ける。発表なしは無理にニュースを作らない。

## Connector-native intake (v0.5)
`catalog/` は正本の全レコードから再生成したページ分割索引。定期タスクは現在のmain SHAで規範と索引を固定してWeb調査し、候補packetをdraft PRへ提出する。`issue_comment`でownerが明示した処理だけをmainのworkerが受け付ける。PR headはデータとして読み、mainのコードでprepare/ingestを実行する。PR headのコードやworkflowを実行しない。旧base・予期しないファイル・別リポジトリ・非公開分類・承認済み成果物を拒否する。生成したcommitを同じPRへ通常のfast-forwardで追加し、検証結果をcommit statusで記録する。`runs/<run_id>/intake.json`に元packetのパスとdigestを保存。`python -m observatory.intake --check` は未処理packetと改変を検出する。既存のschedule prepare workflowとは独立し、定期Actionの変数を無断で有効化しない。詳細は [automated-production.md](../operations/automated-production.md)。
