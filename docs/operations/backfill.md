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
- 1件の正本化・レビュー・マージ後、mainを再固定して次の日付を処理する。複数日をまとめたpacketや同じmain基準から並行マージしない。大きなバックフィルの一括処理は別設計とする。
- 2026-12-13は当日未完了のため、完了後の調査で確定する。暫定原稿は正本Productではない。

## 日次記事の再収集・編集の受入観点

既存カタログと照合し、研究、データ、計算資源、制御・安全、現場導入、産業・資本を横断して観測する。検索枠の消化・一次資料数・新規/既報の別・未確認事項を実際の値として記録する（未実行は未実行）。根拠不足時は件数の目標を設定しない。

日次標準版は「何が起きたか」「技術構造と従来との差分」「既存知識との接続」「限界・反証可能な次の観測」を含む。本文1500〜3500字は根拠が十分な日に適用する編集目安、4500字は既存契約の上限。Fig1〜3点は既存契約内とし、限定形式では図を作らない。本文の短さそのものを不合格にはしない。既存の記事は保存し、新規版のみを対象に意味・根拠のレビューを行う。
