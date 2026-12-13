# DOC-003 / 020 Governance and BizDev extension

参照: [社内BizDevの役割と機能](https://github.com/yamaguchiyoshito/internal-pdm-tora-no-maki/blob/main/articles/internal-bizdev/article.md)、[窓](https://github.com/yamaguchiyoshito/internal-pdm-tora-no-maki/blob/main/articles/window/article.md)、[顧客の役割](https://github.com/yamaguchiyoshito/internal-pdm-tora-no-maki/blob/main/articles/who-is-customer/article.md)、[事業化](https://github.com/yamaguchiyoshito/internal-pdm-tora-no-maki/blob/main/articles/commercialization/article.md)、[フライホイール](https://github.com/yamaguchiyoshito/internal-pdm-tora-no-maki/blob/main/articles/flywheel/article.md)。参照記事の思想を適用する設計提案であり、会社の実際の戦略ではない。

## Organization Overlay
社内の戦略・重点領域・情報管理・評価基準は版と有効期間、承認状態、参照先で管理する。非公開の内容は会社が承認した別環境に保管する。個人repoで内部データを扱わない。既存営業/予算/案件システムが正本なら、権限付き識別子を参照する。v0.8は`overlay`モードのローカル検証契約に加え読み取り専用のレビュー処理を持つ。内部データの取得・同期・公開は未実装。内部の実行環境も会社の承認が必要。

方針変更: 承認済み変更イベント → 旧新の比較 → 参照先の影響解析 → 仮説の再評価案 → 人の判断 → 内部版の更新。公開事実や過去の評価を改変しない。適用日が未来なら当日まで未適用。候補・廃止は適用しない。MVPは`impact`の逆参照を支援。自動の意味的再評価はSkill契約のみ。

## BizDev のデータと責務
| Object | 用途 | 禁止する誤認 |
|---|---|---|
| demand | 現場・事業課題 | AI推測を実需としない |
| capability | 技術・人材・販路・検証能力 | 公開情報を提供合意としない |
| opportunity | 接続仮説/phase/不足条件 | 生成された仮説を商談と数えない |
| window | 開放条件、信号、時期、準備度 | 未確認の窓を開放済みにしない |
| validation | PoC/実案件の仮説・基準・結果 | 技術成功を事業化とみなさない |
| capital_conversion | 関係→機会→資金→技術→信用などの転換 | 期待値を実績としない |
| decision | 承認者の判断、条件、時点 | AI判断を人の承認としない |
| feedback | 関心、質問、訂正、適用経験 | 個人監視/センシティブ推定をしない |

### 7フェーズ（非線形）
長期研究→技術探索→機会形成→実証→初期事業化→拡大→移管。回帰・休眠・撤退を許容。探索では選択肢と研究時間、検証では不確実性の解消、事業化では支払意思・経済性・運営主体、拡大では再現性、移管では自律性を評価。phaseは人が確認した状態を採用しAIは変更案のみ。

### 6つの顧客役割
End User、Economic Buyer、Decision Maker、Gatekeeper、Champion、Beneficiary。利用者数≠承認≠経済価値。全て必須の条件では最も弱い適合を優先。利害マップで提供資源/便益/費用/責任/知財を分離。Champion Kit、Governance Brief、Partner Brief、Decision Brief、Opportunity Dossierを生成する。単なる紹介にとどめず、協力の合理性を設計する。

### Window & Readiness
Windowは課題単位、信号の証拠、条件の状態（unknown/unmet/met）、観測日、owner、next actionを保持。案件/予算/刷新/方針変更を同期。事業機会が成立する条件を全て満たすまではopenにしない。待機中は低費用で提案・説明・評価素材を整備する。初期段階でAIは外部信号のみ探索、内部状態を捏造しない。

### 資本と出口
金融・関係・信用・知識・技術・人的・機会資本の転換を証拠付きで追跡。起動資本と持続資本を区別。資産・既存事業Capability・独立事業の出口を別評価。社内便益と再投資は別イベント。投資・協業・事業移管は人が決定する。資本額の正本は会計/予算側。

### KPIとロードマップ
観測: 根拠確認率、再利用。探索: 有望接続候補。機会形成: 確認済み接点/検証アクセス。検証: 不確実性解消。事業化: 実現経済価値/持続予算。移管: 自走率。事業・プロダクト・プラットフォームのロードマップを独立させ、現行のボトルネックに投資する。定量成果の帰属・ベースラインは人が確認。

## v0.8 実装

[BizDev Intelligence実装設計](bizdev-intelligence.md) に、別ストアの読み取り専用合成、接続仮説、窓のレビュー、方針の有効版・差分、役割と責任、フェーズ別確認、資本転換、派生資料の仕様を追加。会社の実データ取得・同期・承認・公開は未有効化。
