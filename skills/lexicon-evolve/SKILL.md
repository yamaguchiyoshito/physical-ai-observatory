---
name: lexicon-evolve
description: Evolve vocabulary; Physical AI Observatory の処理契約。
---
# Evolve vocabulary

入力: Production Manifest、解決済みRule、対象期間、必要なrecordとProfile。

意味変化、技術カテゴリの分割/統合、新規プレイヤー、観測範囲の拡張を提案。頻度だけで分類を確定しない。

出力候補: candidate,insight,hypothesis。`contracts/schemas/` に従う。未確認を事実として生成しない。出力先はcandidate bundle。

lexicon-delta.jsonの記録日とイベント関連を区別して分析。分類分割・統合はinsight/hypothesisとして提案し、正本のcategoriesを自動変更しない。
