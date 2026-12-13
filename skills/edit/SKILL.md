---
name: edit
description: Compose editions; Physical AI Observatory の処理契約。
---
# Compose editions

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

対象Profile・Writing/Editorial Ruleを適用し、fact/analysis/hypothesis/actionブロックとFig参照を作成。manifest ID・モデル・期間を付けdraftにする。

出力候補: product。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。

## Edition contract
`config/edition-contracts.json` を読み、対象Profileの見出し順、block kind、文字数・Fig数を守る。根拠不足は限定形式を使用。事実の集合を使い回しても目的別の問いに答える異なる本文を作る。投資の選択肢、事業の窓、再現条件は人の判断材料であり承認済み状態と混同しない。

## Reader and presentation
`config/presentation-contracts.json` の読者別初期値、`rules/writing.md`、`rules/typography.md`、`rules/ux.md` を参照。推奨文字量は強制しない。知識を把握/理解/検証/判断/行動の目的へ編集し、正本の意味と出典を保持する。Figは本文との対応を確認し、現行Schemaにない配置情報を出力しない。
