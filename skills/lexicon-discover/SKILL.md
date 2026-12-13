---
name: lexicon-discover
description: Discover entities; Physical AI Observatory の処理契約。
---
# Discover entities

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

新規企業、人物、技術、製品、モデル、dataset、benchmark、規格、用途を抽出。既存Entityと正式名/別名/識別URIを照合。同名異義はcandidate、根拠付きでrelationを提案。

出力候補: candidate,entity,relation。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。