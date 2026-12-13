---
name: review
description: Review candidates; Physical AI Observatory の処理契約。
---
# Review candidates

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

スキーマに加え出典の実在・主張との整合、Figの正確性、社内情報の混入、読者適合性を確認。判断できない箇所を保留。人の承認を代行しない。

出力候補: review notes。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。