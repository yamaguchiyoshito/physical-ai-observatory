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
