# DOC-004 / 007 / 008 / 009 Rules, Editorial, Figure & Brand

## ルール体系
優先順: 法令・Security・承認済み情報管理 > Evidence/Research > Constitution > 承認済みGovernance（事実を上書き不可） > Editorial/Writing/Figure > Profile > 個別依頼。見た目の衝突はDesign Tokenで解決。必須規則が矛盾する場合は生成・公開を保留する。`rules/registry.json` に版・パス・優先度・適用範囲を記録。manifestは解決済みルールファイルのSHA256を記録する。実行時のAIルール遵守はsemantic reviewで確認する。

## 5つの知識プロダクト
| edition | default cadence | unit | target reading time | required content |
|---|---|---|---|---|
| brief | daily/weekly | 期間・重要差分 | 60秒/3分 | 何が変化・なぜ重要・出典 |
| academy | weekly/monthly | 概念・教材 | 5-10分 | 定義・具体例・Fig・関連用語 |
| research | weekly/monthly | 研究テーマ | 15分〜 | 方法・データ・比較条件・限界・未解決 |
| executive | monthly/event | 判断課題 | 10分 | 選択肢・不確実性・必要資源・判断基準 |
| business | weekly/monthly/event | 機会 | 10分 | 顧客課題・提供価値・根拠・不足条件・次の検証 |
| daily-standard | daily | 期間 | 5-10分 | 検証済み差分・技術解説・Fig・仮説 |

読者の理解度、組織上のRole、目的、時間、産業、事業phaseは独立。Profileは組み合わせの既定値。時短は属性ではなく時間制約。予算責任者にも初心者向け説明を付けられる。

## Writing
冒頭で重要差分。事実ブロックはClaimの版を参照し、数値に評価条件を付す。Insightは根拠からの解釈、Hypothesisは検証可能性、Actionは提案とする。確認できないことを断定しない。デモと量産、予定と実績、発表日と発生日を区別。引用は原典の利用条件に従う。社内戦略への関連性は別ラベル。不要な誇張、同じ情報の再掲、テーマの水増しを避ける。

## Figure IR
Figure recordはmessage、kind、evidence_type、nodes/edgesまたはdata、caption、refsを持つ。関係の意味をデータとして記述し、色はdesign tokensで供給する。MVP rendererはarchitecture/causal/timeline/comparison/landscapeのグラフ形式（最大12ノード）とquantitativeの非負バー（最大12項目）。任意の図解や完全な自動レイアウトではない。PNGは任意CairoSVG。SVGの外部参照、script、HTML注入を許さない。図の配置は説明用、実測は単位と出典が必要。重要な図は人が視認性・内容をレビューする。

## Brand
観測所、研究ジャーナル、知識地図。静かで分析的、信頼性と好奇心。名称はPhysical AI Observatory。タグライン: Observe the world. Reveal its structure. Enable action. 初期色は深緑 #193f3b、補助緑 #56786e、黄土 #c7834e。`design/tokens.json` に定義。意味の区別は文字ラベルにも表現し、色だけに依存しない。本文の見出し、出典、状態ラベルを共通化。ブランド変更は再描画で済ませ、知識や意味構造を変更しない。
