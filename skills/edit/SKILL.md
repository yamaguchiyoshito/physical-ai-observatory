---
name: edit
description: Compose editions; Physical AI Observatory の処理契約。
---
# Compose editions

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

対象Profile・Writing/Editorial Ruleを適用し、fact/analysis/hypothesis/actionブロックとFig参照を作成。manifest ID・モデル・期間を付けdraftにする。

出力候補: product。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。