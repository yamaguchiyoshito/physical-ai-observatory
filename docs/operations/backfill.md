# 2026年バックフィル

対象: 2026-01-01〜2026-12-13の既存日次・月次レポート。全文をそのまま正本にしない。元の文章/図を利用できる場合も未検証の参考入力として扱う。引用参照やリンクが見つからない場合は架空の出典を補わない。

月ごとに `prepare --period backfill --start YYYY-MM-01 --end YYYY-MM-DD --as-of YYYY-MM-DD` を実行。過去時点に取得された事実ではなく現時点の遡及観測なら、as-ofは実際の調査日とし、periodだけ過去にする。比較期間内の出来事を検証し、後日改訂資料はその時点を記録する。Source/Claim/Event/Entity/Relation/Insight/Hypothesisへ分解。公式情報を再確認し、一次情報と二次情報を区別する。疑わしい名称や数値は候補/未確認として隔離。旧図はFigure IRとして意味を検証して再構築。前後月の重複はEvent IDを解決し、新しい版を追加する。月別PRと差分レビュー後に年間ビューを生成する。既存ChatGPT会話の内容を自動取得する仕組みは未実装。


## 日次記事の再生成 — daily-backfill

月次の `backfill`（研究版・標準版）と、過去の1日を対象とする `daily-backfill`（日次標準版・Brief）は独立したpipelineとする。通常のscheduled dailyは前日だけを対象とする既存規則を維持する。

例: 2026-12-13に調査した12月1日分の候補を、ローカルのmain固定checkoutからprepareする。

```bash
python -m observatory prepare --period daily-backfill --start 2026-12-01 --end 2026-12-01 --as-of 2026-12-13 --out build/backfill-20261201
```

- period.start = period.end < as_of。日付はJSTの対象日と実際の調査日を区別し、未完了日・未来日・複数日を拒否する。
- 1日ごとに daily-standard と brief を1件ずつ作成する。既存記事があればIDと版を確認し、新しいrevisionとして追加する。根拠不足日は限定形式とし、水増ししない。
- 過去月のEvent/Claim/Sourceを再利用し、一次資料を再確認する。候補と確認済みを分ける。後日入手資料の発表日・取得日を改変しない。
- 連携経路は `observatory/intake/daily-backfill/YYYY-MM-DD/<main SHA 12桁>` と `intake/daily-backfill/YYYY-MM-DD/<main SHA 12桁>.json`。packet.period_type は daily-backfill、schema_version は1.0、as_of と recorded_at は実際の調査日。
- 通常intakeと同様にowner作成の同一repo draft PRへデータJSON1ファイルのみを提出する。ownerによる `/observatory materialize`、trusted mainでの検証、正本の不変版追記、レビュー、明示承認と公開の境界は維持する。
- 1件の正本化・レビュー・マージ後、mainを再固定して次の日付を処理する。単日の連続実行では同じmain基準から並行マージしない。複数日の処理は下記の専用バッチを使用する。
- 2026-12-13は当日未完了のため、完了後の調査で確定する。暫定原稿は正本Productではない。

## 日次記事の再収集・編集の受入観点

既存カタログと照合し、研究、データ、計算資源、制御・安全、現場導入、産業・資本を横断して観測する。検索枠の消化・一次資料数・新規/既報の別・未確認事項を実際の値として記録する（未実行は未実行）。根拠不足時は件数の目標を設定しない。

日次標準版は「何が起きたか」「技術構造と従来との差分」「既存知識との接続」「限界・反証可能な次の観測」を含む。本文1500〜3500字は根拠が十分な日に適用する編集目安、4500字は既存契約の上限。Fig1〜3点は既存契約内とし、限定形式では図を作らない。本文の短さそのものを不合格にはしない。既存の記事は保存し、新規版のみを対象に意味・根拠のレビューを行う。


## 日次バックフィルのバッチ化 — daily-backfill-batch

1提出は従来どおりデータ専用JSON1ファイル。複数の完了日を対象とする場合のみ、`contracts/schemas/intake-batch.schema.json` に準拠した envelope を使う。子packetは既存の daily-backfill の完全なpacketで、子ごとに日次標準版とBriefを生成する。

- 2〜7日（非連続日可）、合計500レコード以下、envelope全体2,000,000バイト以下。子packetは対象日の昇順、重複日禁止、同一main SHA・同一の実調査日。外部参照は既存正本、または先行する子packetのレコードに解決できなければ拒否。将来の子packetを先に参照しない。
- envelopeのperiodは最初と最後の対象日。period_typeはdaily-backfill-batch。日次処理のスケジュールと単日manifest schemaは変更しない。
- ブランチは `observatory/intake/daily-backfill-batch/<end>/<base SHA先頭12桁>`、提出ファイルは `intake/daily-backfill-batch/<end>/<base SHA先頭12桁>.json`。
- ownerによる従来のmaterializeコマンドでtrusted mainのworkerが処理する。単日prepare/ingestを順次再利用するが、全日分を隔離storeで検証する。1日でも失敗したら正本出力・pushは実行しない。GitHubには成功した全日分のみ1コミットで送る。
- 各子packetの元データ、個別Manifest/Bundle/Receipt/Intake auditを保存。バッチのenvelopeと対応表 `intake-batch-receipts/<end>/<base SHA先頭12桁>.json` は個別run ID・packet digestを保持する。
- CIのintake checkは単日監査に加えてenvelope、全child、バッチreceiptの一致を再検証し、未展開・欠損・改変・複数バッチへの重複割当を拒否する。
- ローカルの通常例外は新規ファイルを取り消す。プロセス強制終了に対するファイルシステムレベルの原子性までは保証しないため、再試行前に不完全出力を点検する。既存レコードを上書きしない。
- materializationは承認でも公開でもない。draft、通常CI、人のレビュー、明示的なマージとPages反映は引き続き独立工程。

提出例（構造の説明のみ、架空値・省略のまま送信しない）:

```json
{
  "schema_version": "1.0",
  "base_commit": "<current-main-sha>",
  "period_type": "daily-backfill-batch",
  "period": {"start":"2026-11-01","end":"2026-11-03"},
  "as_of":"2026-12-13",
  "packets":[ "<full daily-backfill packet for Nov 1>", "<full daily-backfill packet for Nov 3>" ],
  "notes":"evidence scope and limitations"
}
```

この方式は、3〜7日単位を目安に調査・編集・レビューを分割し、PR数とCI起動数を減らす。処理速度・運用コストの実測改善は実データバッチの完了後に記録する。
