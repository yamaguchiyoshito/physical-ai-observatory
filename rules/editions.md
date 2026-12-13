# Knowledge Product contract

- 共通知識を役割別の認知目的へ変換する。初心者＝理解、Brief＝把握、Research＝検証、Executive＝判断、Business＝行動。日次標準版も独立した契約を持つ。
- `config/edition-contracts.json` に定義された順序・見出しと最低限のblock kind、本文文字数上限、Fig数に従う。本文の事実は版付きverified Claimを参照し、行動案にも根拠又は仮説を付ける。本文上限は日本語編集予算であって読了時間の実測ではない。
- 根拠不足の場合は単一見出し「観測範囲と根拠の不足」にcontextブロックだけを記述し、探索範囲、何を確認できなかったか、次の観測を明記する。図解・事実・分析を捏造しない。別のProfileの本文を単純に再ラベル化しない。
- Academyは前提知識と例、理解確認。Researchは方法・データ・同一条件での比較・限界・再現案。Executiveは複数の選択肢・費用負担・追加資源・不確実性・投資判断条件。Businessは課題仮説・提供価値・窓・検証先・撤退条件。Briefは選別し、関連する詳細版の参照を妨げない。
- 契約は構成の最低条件であり、事実と解釈の正しさ、想定読者の理解、投資の妥当性は別途レビューする。実際の顧客需要、支払意思、社内予算、事業の成立は未確認なら未確認と記す。
- 過去のProductは生成時のルールで保持する。新規Core ingestのみ新しい契約を適用する（demoは旧fixtureを維持）。既存のレポートの無断改変・承認・公開はしない。

## Presentation contract
`config/presentation-contracts.json` は読者・認知目的・表示密度・推奨文字量・レイアウトの設計値。既存の `config/edition-contracts.json` が必須条件の正本であり、推奨文字量は最低字数ではない。Fig配置は明示的な対応がある場合だけ関連箇所へ置く。新たなPresentation Manifestを現行Schemaへ勝手に追加しない。
