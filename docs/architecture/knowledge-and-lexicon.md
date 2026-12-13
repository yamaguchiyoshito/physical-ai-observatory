# DOC-002 / 017 Knowledge and Living Lexicon

## データモデル
正本は `data/core/<type plural>/id.vN.json`。JSON Schemaは `contracts/schemas/record.schema.json`。識別子は生成時に発行し変更しない。revisionは1から連番。各参照は `{id, revision}`。`recorded_at` は記録時刻、`effective_from/until` は関係/方針の有効日、`occurred_on` は事象日、`published_on` は発表日、`observed_on` は観測日。未知の事象日・発表日はnullで保持する。区別できない場合は推定しない。

| type | 正本の内容 |
|---|---|
| source | URL、タイトル、公開日、取得日、一次/二次、確認状態 |
| claim | 検証可能な単一の主張、出典の該当箇所、条件 |
| event | 発表・公開・契約・実証等、日時、関連Entity/Claim |
| entity | 名称、別名、短い定義、分類、根拠 |
| relation | 主体・客体・型・有効期間・根拠 |
| candidate | 未解決語彙、観測根拠、解決状態 |
| insight | 解釈と根拠 |
| hypothesis | 仮説、支持/反証、検証方法、状態 |
| figure | 意味構造、参照、定量データ |
| product | 対象期間・Profile・manifest・文章ブロック・Fig参照 |
| policy, demand, capability, opportunity, window, validation, capital_conversion, decision, feedback | OverlayまたはデモのBizDev関連オブジェクト |

## Entity resolution
企業、人物、技術、概念、モデル、製品、データセット、ベンチマーク、標準、用途・産業を区別。正式名・別名・言語・識別URIを照合。名称の一致だけでマージしない。同名異義は候補として保留。新規の確認済みEntityを登録できるが、定義の意味変更・統合・分類変更は人のレビュー対象。別名は廃止しない。後継モデルは別Entityにして `supersedes` で接続する。所属・協業・投資は有効期間・根拠が必要。候補は観測拡張の入力であって、事実ではない。

## 日次→週次→月次
日次: 語彙候補、Entity/Relation、出典候補。週次: 定義の充実、同名異義、関連研究、候補Watchlist、用語集。月次: 意味変化・新規カテゴリの提案、技術系譜、プレイヤー変動、語彙の陳腐化。頻度だけでカテゴリを決めない。既存の技術概念と自社独自の仮説を混同しない。

## 探索配分
初期値は既知50%、戦略30%、未知20%（設定案）。戦略枠は内部方針なしの場合に既知/未知へ再配分する。情報源追加は公式URL/ライセンス/取得条件を検証してPRで承認。数だけ増やさず、発見の有用率と重複率を測る。MVPのcontext resolverは確認済みentityの名称をwatchlist候補として返し、自動的に外部URLを巡回しない。

## 訂正・時点
訂正は新revision、派生物の再検討は `impact` で逆参照を辿る。過去の知識/方針での再現（Historical Replay）と現行方針での再解釈（Current Reinterpretation）を分ける。MVPはas-ofでrecorded_atまでの版を選択し、snapshotのdigestを固定する。過去時点に実際に収集された資料がなければ「遡及調査」と表示し、当時の完全再現とは呼ばない。

## 読者向けLexicon
正本の定義を元に初心者向け説明・技術解説・事業への意味を生成する。数値、所属、現況は時点を付記。MVPの静的サイトでは検索可能な用語一覧（ブラウザ標準検索）、関連recordへのリンクを生成する。高度なインタラクティブグラフは次フェーズ。
