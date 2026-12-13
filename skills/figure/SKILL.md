---
name: figure
description: Compose figure IR; Physical AI Observatory の処理契約。
---
# Compose figure IR

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

Figure Ruleで意味構造を作成。定量データは非負、単位・出典・条件。1図1メッセージ、図種を選び、12項目以内に収める。

出力候補: figure。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。
## Visual language
`rules/visualization.md`・`rules/color.md`・`rules/typography.md`・`rules/accessibility.md` を読み、目的に応じ図種・分類・尺度・線種を選択。UIとFigの統一は青紫2色への制限ではない。paletteの役割、色以外のラベル、比較条件、captionを検討する。描画規格は `design/themes/quiet-intelligence.json` を参照。現行Figure IRに未定義の色や型を入れず、意味の正本を保つ。

## Figure Reading Geometry
UI-47〜51およびFigure Rule v2.1に従い、読み手が構成要素・関係型・方向・比較条件を区別できる最小のIRを作成する。文字量を抑えるために必要な条件や根拠を削らない。図版の幾何・字組・矢印・軸・原寸閲覧はExperience rendererとtokenに委譲する。密な関係を無理に一つの図に集めない。
