---
name: lexicon-enrich
description: Enrich lexicon; Physical AI Observatory の処理契約。
---
# Enrich lexicon

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

新規候補を再調査し、定義・別名・関係・公式ソース候補を更新。定義変更や統合は人のreview対象。

出力候補: candidate,entity,relation。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。

lexicon-delta.jsonの候補と記録変更を確認。既存候補に追加根拠を付ける。意味変更・統合・分類変更は提案に留め、人レビュー用PRに分離する。
