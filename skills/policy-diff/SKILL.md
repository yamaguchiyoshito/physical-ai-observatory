---
name: policy-diff
description: Review policy change; Physical AI Observatory の処理契約。
---
# Review policy change

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

承認済みの新旧方針と有効期間を比較。影響した仮説・事業評価・配信先を抽出。公開事実は変えない。

出力候補: impact proposal。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。