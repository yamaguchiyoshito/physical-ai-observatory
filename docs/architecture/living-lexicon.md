# DOC-017–019 Living Lexicon / Entity Resolution / Observation Frontier

## 責務と境界

正本は `data/core` の版付きrecord。検索索引、語彙差分、観測計画、解決候補は再生成可能な派生物。Pythonは照合・重複防止・予算配分を担い、ChatGPTは意味抽出・一次情報の確認・研究と概念の接続を担う。定義変更・統合・分類変更の承認は人が行う。外部データの取得、任意URLの巡回、公開、認証、社内Overlayの読み込みは本モジュールの責務ではない。

## 入出力

| 出力 | 生成処理 | 内容 |
|---|---|---|
| `lexicon-index.json` | prepare / lexicon | 全Entityの名称・別名・日本語名・型・識別URI・版・根拠参照、Relation、候補、曖昧名索引 |
| `lexicon-delta.json` | prepare / lexicon | 対象期間の記録日ベース差分、発表/出来事に関連する語彙、分類別集計 |
| `observation-plan.json` | prepare / lexicon | 観測枠の配分、ローテーション済み検索候補、未割当枠 |
| `resolution.json`（任意のパス） | lexicon-resolve | 照合結果、新規candidate・candidateの追加根拠を保持したrevisionの提案 |

`prepare` は文脈上限200件と語彙索引を分離する。語彙が多い場合は対象語だけを `lexicon-lookup` または索引で参照し、全ファイルを常にプロンプトへ投入する必要はない。索引は対象日時点のrecordのハッシュを持つ。manifestは入力データ全体と、ルール・設定・処理コードのハッシュを固定する。個々のrecordとその版への根拠参照を優先する。

## Entity Resolution

名称はUnicode NFKC、casefold、空白の正規化で照合する。技術の記号・版番号を削除しない。URIはscheme/host大小文字、末尾スラッシュ、fragmentの差を正規化し、パスやqueryは保持する。

| 照合結果 | 取り扱い |
|---|---|
| identity-match | URIと名称/型の矛盾がない既存Entityを参照候補にする |
| name-match-review | 既存IDを提示、出典による同一性確認が必要 |
| ambiguous-review | 同名異義・URI/型矛盾・非アクティブ語彙。候補として留保 |
| unrecognized | 新規候補の作成を検討 |
| existing-candidate | 既存候補を再利用、新規登録しない |
| candidate-revision | 根拠・照合候補を追加した版を提案 |
| candidate-history-review | 解決済み・棄却済み・重複候補の履歴を人が確認 |

`lexicon-resolve` に `lexicon-mentions.schema.json` 準拠の根拠付き言及配列を渡す。同じ候補のIDは型と正規化名称から決定する。既存の候補IDはそのまま再利用する。同一根拠の再投入はno-op。新しい根拠があればrevision+1。新規Sourceを同じ実行で調査した場合、`--staged-sources` でsource record配列を渡す。候補の参照先を含めて検証するが、sourceもcandidateもこのコマンドでは永続化しない。最終的にsourceと提案recordを通常の候補bundleに含め、manifestとともにingestする。

新規Entity/Relationを一次情報で確認できた場合は直接候補bundleに提案できる。ingestのsemantic gateは同じ型・正規化名称が衝突する新規Entity、candidateの二重登録、同一主客体・関係型・期間の関係重複を拒否する。逆向き関係、意味的に近い別名、相互に重なる期間の関係は別問題であり、AIと人によるレビューで扱う。既存Entityの意味・名称・分類変更、別名/URI削除、統合・廃止、候補の確定/棄却は、AI ingestから独立した人レビューPRで扱う。

## 観測範囲の発展

`config/lexicon.json` の初期検索枠30、`config/observation.json` の既知50%・戦略30%・探索20%を用いる。Coreに承認済み社内戦略がないため、戦略枠を既知/探索の重み比50:20で比例再配分（既知21、探索9）。端数は最大剰余で配分する。探索枠は最大半分を未解決語彙に充当し、残りは既存語彙に依存しない広域テーマ。既知語彙・候補・広域検索を日付でローテーションする。枠が埋まらない場合はunallocated_slotsを明示する。枠は検索候補数であり、検索APIの実行回数、予算額、情報取得件数ではない。queryやURIは外部データとして扱い、自動アクセスを認可しない。

## 周期と時点

- 日次：新規言及、既存ID照合、Source/Entity/Relation/candidate候補、翌日の検索計画。
- 週次：未解決候補・追加根拠・関連概念をレビューし、定義充実や関係の提案を生成。
- 月次：分類別の変化、関連イベント、新規プレイヤー、意味変化・分類変更の仮説を形成。分類体系は自動変更しない。

遡及調査では発表日と記録日が異なる。記録日ベースの語彙追加を過去の月の「当時の発見」として集計しない。

## 次フェーズ

無人実行にはChatGPT側の継続実行、一次情報の確認、manifest/bundle受渡し、GitHub PR作成、失敗・再実行管理が必要。現段階は知識基盤側の決定論的機能とprepare/ingestへの統合であり、AIによる意味抽出や外部観測の無人稼働を宣言するものではない。
