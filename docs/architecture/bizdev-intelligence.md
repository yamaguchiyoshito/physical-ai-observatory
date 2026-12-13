# BizDev Intelligence v0.8 — evidence-linked opportunity review

状態: 実装された読み取り専用の検討支援。会社としての承認・実案件の検証・自動投資判断は対象外。

## 責務とデータ境界

Core（公開情報による知識） → local review engine ← Organization Overlay（承認済みの環境にある社内正本の参照・版付き記録）。CoreはOverlayを参照しない。出力は隔離したローカルディレクトリ内のレビュー資料だけ。GitHub Actions、ChatGPTの外部情報収集、Knowledge Experienceの公開・previewには内部データを渡さない。CRM/会計/案件管理の正本を置換しない。

`examples/bizdev/` は全て架空の組織・案件・合意・資源のfixture。実際のOverlay検証を通すため分類欄だけはinternalを使うが、実在の機密は含まない。実際の公開研究記録を参照する箇所は、技術の可能性を示すためであり架空の主体との協業を示さない。

| モジュール | 入出力・境界 |
|---|---|
| `observatory.bizdev.inspect` | 正本の二つの辞書とas-of、任意のstakeholder plan → review-only JSON。状態更新なし |
| `extensions/bizdev/config.json` | 7事業フェーズ＋休眠・撤退、確認項目、6顧客役割、7責任項目 |
| `stakeholder-plan.schema.json` | 役割・責任の提案/確認を、機会の版と根拠へ接続するローカルsidecar |
| `policy_changes` | 記録日と発効日で適用方針を選択、旧新の差分と再評価候補 |
| `write_reports` | Portfolio / Opportunity Dossier / Decision Brief / Champion Kit / Governance Brief / Partner Brief |

## 処理

1. Core/OverlayのSchema、型、版、情報分類、相互参照を既存validatorで検証。as-of JSTの日単位で利用できる版を確定し、欠けた依存は拒否。入力と設定のSHA-256を記録する。
2. 有効な公開Entityの根拠閉包を需要・能力に割り当て、共通するEntity IDの逆索引で候補を照合。接続候補は全てconnection-hypothesis。類似語や公開企業情報だけで協力意思・予算・実需を推定しない。候補の順序は共有ID数とIDで決定し、確率や経済効果ではない。
3. OpportunityごとにWindow/Validation/Capital/Decisionを整理。古い版、無効になった方針、撤回・訂正などを記録。窓は記録済みopen/captured、確認参照、対象日、全条件の現行根拠、記録上の機会確認を同時にチェックする。公開技術だけで内部条件を充足させない。窓の実際の開放や確認者の真正性の判定ではない。
4. フェーズ別の確認項目を評価。研究では選択肢・探索時間を重視し、機会形成では需要・能力・スポンサー・窓・役割、検証では計画と結果、初期事業化以降では責任・持続資本・再現性等の記録を確認する。記録の有無のチェックであり、検証成功、経済性や事業の成熟度の証明ではない。否定結果も保持する。自動phase遷移・採否判断は常に行わない。
5. 人が入力した6役割/7責任のsidecarを照合。未入力はunknown。confirmedにはactor/confirmation参照、現行のローカル根拠が必要。データの保護境界はrestricted→internalへの参照を拒否する。証拠の意味・承認者権限・当事者の合意は別途確認する。
6. 起動資本と持続資本、expected/agreed/acquired/realized/revokedの記録件数を集計。金額・実現価値の集計はしない。現在の機会ごとにレビュー用資料を生成する。

## 方針変更と再評価

同じpolicy IDの最新版が未来発効やproposedなら、現在有効な承認版を選ぶ。退役・有効期限切れなら旧版へ勝手に戻さない。`--previous` と `--as-of` の差でactivate/deactivate/revisedを求め、明示参照がある機会にはexplicit-reference、ない機会にはapplicability-unassessedを付す。意味的に影響なしとは判定しない。担当者が影響と追加制約を確認し、別途承認済みの版を登録する。Coreの事実を書き換えない。

## 実行と運用

```bash
python -m observatory.bizdev --demo --as-of 2026-12-13 \
  --previous 2026-12-12 --out build/bizdev-review-20261213
```

このコマンドは固定fixtureを利用する。実際のOverlayについては、会社の承認を受けた環境に限定して `--local-overlay --overlay /approved/overlay/data --stakeholder-plan /approved/overlay/stakeholders.json --out /approved/reviews/new-review --as-of YYYY-MM-DD` を用いる（パスは説明用、現在のアクセス許可や存在を示すものではない）。`--local-overlay` は承認そのものを与える機能ではない。入力、正本、出力を分離し、社内データの入力と出力をこの個人リポジトリの外に要求する。出力ディレクトリは新規でなければならず、ローカル出力は最上位を0700で生成する。保護されたストレージ・ACL・ログ・端末管理は運用側の責任。CLIはローカルエラーの内部本文を表示しない。

日次は公開技術の観測、週次は候補探索と成立条件のレビュー、月次はフェーズ・検証・資本転換のレビュー。実際の組織データを読むスケジュールや外部同期は未有効化。既存の公開知識生産タスクとは独立させる。出力資料の再配布・公開には別の承認が必要。

## 受入・残課題

- 実データ715 recordと架空の17 revision/2機会/3接続仮説で再現できる。`examples/bizdev/core-snapshot.json` に13回のrun receiptと715件のdigestを固定し、後日の追加・改訂からfixtureを分離する。実際のCoreの件数は今後変動する。fixtureの評価日は固定。
- 未来の方針、廃止、期限切れ、失効した根拠、公開技術だけの窓、未知の役割、持続資本の期待と獲得、PoCの否定結果、入力境界を検証する。
- 実組織への導入には承認済み環境、データ責任者・アクセス権・根拠参照方式、フェーズごとの人の判断、CRM/予算等のアダプタ、レビューの運用が必要。接続候補の精度、効果、組織の採用は未測定。DossierはCRMでも決裁記録でもない。
