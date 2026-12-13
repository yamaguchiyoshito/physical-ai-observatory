---
name: verify
description: Verify claims; Physical AI Observatory の処理契約。
---
# Verify claims

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

出典に照合し、主張・値・単位・条件・評価主体・限界を分離。verifiedは一次資料を確認した場合に提案。ソースが確認できない場合はdraft。

出力候補: source,claim,event。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。