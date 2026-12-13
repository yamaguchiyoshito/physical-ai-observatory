---
name: impact
description: Assess dependencies; Physical AI Observatory の処理契約。
---
# Assess dependencies

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

対象recordの逆参照を辿り、影響するFigure/Product/Insightを特定し、再生成範囲を提案。

出力候補: impact report。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。