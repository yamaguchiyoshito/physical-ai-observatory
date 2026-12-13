# Implementation roadmap and acceptance

事業ロードマップ: 最初に社内BizDevの技術探索、説明資料再利用、顧客課題との接続候補の品質を検証する。需要/接点/予算は実際の担当者の合意を得る。事業成果を作る前にCRMの置換をしない。

プロダクトロードマップ: 日次Brief/標準版→語彙一覧→週次Academy/Research→月次Executive/Business→Dossier/Champion Kit。利用者と予算責任者、承認者の異なる評価を得る。

プラットフォームロードマップ:
| phase | deliverable | acceptance | 状態 |
|---|---|---|---|
| 0 | Architecture/ADR/Constitution/Rules/Profiles | 設計入口、責務境界、情報分類、版管理 | MVP配置 |
| 1 | Record schema/CLI/CI/Figure IR | demoをvalidate/render、異常系test、no-op再投入 | MVP配置 |
| 2 | GitHub/ChatGPT vertical slice | private repo、CI成功、1回の実データ調査からPR、出典の人レビュー | 初期実データPR/CI成功 |
| 3 | Daily/weekly/monthly | manifestの周期別選択、3サイクルの実行、同一期間の再実行と訂正伝播 | 3周期の契約・候補PR変換を実装、定期実行の実績確認は別途 |
| 4 | 2026 backfill | 原文候補を再検証し、月別PR。出典不明は隔離 | 2026年12月13日まで12回main統合済み |
| 5 | Living Lexicon evolution | 未知語の候補→解決、別名、関係、有効期間、探索候補の反映 | 索引・候補/重複ゲート・検索計画・3周期prepare実装。意味抽出/レビューは次の実行工程 |
| 6 | Organization Overlay | 承認済み環境、正本参照、方針変更時の影響試験、漏洩防止 | 読み取り専用合成・方針差分・架空データで検証。社内実データ連携は未実施 |
| 7 | BizDev | Demand/Window/Opportunityを実際の担当者と評価、検証ポートフォリオ | 接続仮説・条件/phase/資本レビュー・派生資料実装。実担当者・実案件の検証は未実施 |
| 8 | Distribution | 承認済み社内サイト/配信、feedback、権限 | 未実施 |
| 9 | Knowledge Products / Experience | 5読者別編集、横断検索、時系列、関係図、根拠遷移、preview/承認分離 | 5読者別生成、10ビューのオフライン閲覧とCI artifact生成を実装。配信未有効化 |

各段階で事業、利用者価値、基盤のボトルネックを分離して評価する。次段階に進める条件を人が判定。収集の自動化より先に出典・品質・安全境界を成立させる。

## 運用KPI
検証済みClaimの根拠カバレッジ、訂正処理リードタイム、語彙候補の有用率、Fig再利用数、対象者の理解形成、実在する有効接点・検証機会、PoCによる不確実性低減、実現価値、持続資本・事業部自走。初期値は未測定。長期研究を短期売上で評価しない。
