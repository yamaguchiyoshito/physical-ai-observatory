# DOC-020 Knowledge Experience / v0.7

## Purpose
知識資産を記事数で消費させず、異なる入口から同じ根拠・概念・関係へ到達できるようにする。Coreの版付きrecordが正本。サイトのためのDB、AI、独自記事・評価点は不要。

## Views and interaction
| View | 認知目的 | 入力・表示単位 |
|---|---|---|
| Overview | 全体と最近の変化 | 最新版の件数、出来事の月別分布、読者別レポート |
| Reports | 読む | Profile、終了月で絞るProduct |
| Timeline | 時間で捉える | Eventの発生日、なければ発表日、別に観測日 |
| Living Lexicon | 語彙を理解する | Entity、定義、別名、日本語名、カテゴリ |
| Players | 主体を調べる | organization/personのEntity |
| Atlas | 関係を辿る | 選択Entityの登録済みRelationの近傍（図は最大12、一覧は全件） |
| Evidence Radar | 観測の偏りを知る | 多重分類されたカテゴリ別語彙数、出来事分布。成熟度・市場シェア・ランキングではない |
| Figure Library | 説明資産を再利用する | Figureの型・根拠種別、SVG/任意PNG、参照と条件 |
| Business | 仮説・判断材料を探索する | Hypothesis/Insight、Executive/Business等のProduct。案件・需要・合意の実在を意味しない |
| Evidence | 根拠を検証する | Claim、Source、Candidate、Relation |
| 横断検索 | 必要な記録を発見する | NFKC・小文字化、空白区切りAND検索、タイプ絞り込み。外部検索なし |

詳細パネルは exact record ID + revision を保持。直接参照、出典を遡る参照、逆参照、旧版、訂正要否を表示する。Entityに紐づくEventのClaimと同じ主張を参照するProductを関連レポートとして示す（意味的な同一性の推論ではない）。AtlasはEntity IDで近傍を集約し、Relationの端点版・方向・根拠・期間は詳細に表示する。図の距離・位置・サイズから意味的な強さを推定しない。リンクは `#view=lexicon&record=ent-vla.v1` 形式。オフラインのため共有時には同じ版のHTMLが必要。履歴/前後移動はブラウザ標準のhash変更。ページング30件（カード18件）。

## Architecture and design
`observatory/experience.py` がstoreの検証、公開範囲選択、Figure IR描画、HTML生成を担当。`design/experience/app.css`・`app.js` は閲覧状態と表示だけを担う。`design/tokens.json` をブランド色・背景・文字色の正本とし、DAGの意味やデータを画面側で変更しない。表示データはJSONで同梱し、DOMのtextContentで構築。SVGは既存の安全なFigure IRレンダラで生成し、data URIの画像として格納する。ネットワーク、CDN、外部フォント、外部JS、分析トラッキング、Webストレージは使用しない。CSPで実行スクリプトとstyleをハッシュ固定、外部通信を禁止。外部出典は明示操作によるHTTP(S)リンクのみ。PNGは生成されたローカル相対パス。サイトは小規模のオフラインsnapshotであり、動的Web APIやサーバー運用は不要。件数が大きくなればページ分割データへ移行する。

## Release boundary
Coreは公開情報に基づくものだが、個人privateリポジトリに置いた知識の公開承認ではない。`--preview` は未承認を含む私的閲覧モード（デモは必須）。組織Overlayは出力拒否。非previewは現行参照かつ承認済みProductを根として、その厳密な参照閉包だけを出力する。出典・Claim・Entity・Event・Relationは検証済み状態、Fig・Insightはreview済み、Productはapprovedが必要。明示されたHypothesisは状態を保持する。候補、draft、旧版への陳腐化参照がある場合は当該Productを除外する。許可外データは画面だけで隠さずHTMLにも含めない。既存出力ディレクトリの再利用を拒否し、previewの残留を防止。配信先・承認者認証・権限は別途必要。現時点で承認済みProductは0件なので非previewは空のビューとなる。

## Acceptance
- データ契約・参照・分類を検証し、715件（2026-12-13時点）の既存レコードを変えずにpreview生成。191 Entity、69 Event、29 Product、21 Figure。
- Pythonテスト: 参照閉包、承認境界、旧版、出力先、inert JSON、実データ。Nodeによる構文検証。
- ブラウザ操作: 全角略語で横断検索→語彙詳細→Atlas、Academyフィルタ→詳細、図解表示、10ビュー、hash、390px幅。実行環境のURLアクセス制限下で生成HTMLを直接Chromiumへロードして検証。実際の社内ホスティング・ブラウザ互換性・アクセシビリティの全面評価は未実施。
- CIが `knowledge-experience-private-preview` を生成（7日間保持）。認証済みのリポジトリ閲覧者用。GitHub Pages、外部公開、社内チャネルへの配信はしない。

ブラウザ試験の再現（任意の承認済みChromiumを指定。Playwrightは開発・検証専用）:

```bash
python -m pip install 'playwright>=1.50,<2'
python -m scripts.check_experience_ui --site build/knowledge-experience --chromium /path/to/chromium
```

## Design Foundation v1.0（規範の更新）
[Design System](../design-system/README.md) を今後のUI・Fig・レポート表現の設計正本とする。白/青/紫のQuiet Intelligenceと拡張palette、読者別表示、Typography/Spacing/Visual Grammarを統一した。上記v0.7の実装記述は移行前の説明として残す。Global Shellの移行内容を次に記録する。

## Global Shell / Quiet Intelligence
- observatory/design_theme.py がPrimitive/Semantic/Visualization/Typography/Geometryを検証・解決し、CSPハッシュ付きCSSとFig palette、表示契約のナビ/Atlas分類を生成する。
- 白い224pxのサイドバー、観測/読む/探索/判断・行動、56px目標の検索ヘッダー。狭幅はメニューの開閉と単列表示。日本語ラベル、focus、deep link、検索クリアで元のビューへの復帰。
- 概要は発生・発表日順の最新Event、5読者向けの最新収録Product、最近の出来事、補助的な登録件数の順。重要度の推定や特集ID固定を行わない。未収録はそのまま示す。
- Experience SVGは共通semantic色（単一系列は青）を利用する。Atlasでは既存Entity型を明示的な5グループへ割り当て、色と型ラベル・凡例を併用する。距離の意味を変えない。旧standalone renderは互換維持し、Figure IRや数値を変更しない。
- Reader専用レイアウト、Fig配置、個別ビューの構造、図の幾何・縮小表示、色覚・WCAGの全面評価は後続。公開境界、既存ルートID、外部通信禁止、知識正本は維持。

## Reading Experience
- Productを選択すると起点のviewを維持したまま独立Readerを表示する。旧版を含む既存の #view=reports&record=... リンクは引き続き有効。補助根拠を inspect=... として追加し、記事本文を再描画せず参照ペインを開閉する。記事を閉じると一覧の絞り込みとページを保持する。
- 本文は704px上限、17px/1.8、段落・節をtoken化。実際のsection headingを目次に使い、根拠を短い番号で表示して同じ版へ移動する。監査情報は閲覧UIに描画しない。レビュー状態・旧版・注意は常時表示する。
- Profileの時間は読了実測値ではなく設計目安。Reportsは記事一覧、標準/高密度の切替。表示切替は事実・根拠・状態を変更しない。
- design/presentation/figure-placements.json は編集者が指定したexact Product/Figure revisionと節番号/見出しの配置契約。特集4本・6図を照合して配置。未指定Figは巻末へ、順序と根拠を維持する。新規ProductのSchemaは変えない。公開用HTMLへ未承認Productの配置情報を混入させない。
- Figは拡大・数値/関係一覧・評価条件・根拠・保存を提供。SVG幾何そのものの全面改善は後続。
- 参照ペインは非モーダル。記事は保持し、Esc/閉じるで戻る。モバイルは画面内ペインで詳細確認できる。公開・データ・定期実行・ホスティングを変更しない。

## Exploration Experience
- Timeline: 発生日（不明時は発表日）/発表日/観測日を切替。月・種別・局所検索・並び順。各Eventの3時点・関連Entity・Claim数を表示。遡及観測の集中を発生の集中と誤認させない。
- Lexicon: 正式名・日本語名・別名・定義、名称索引・種類・カテゴリ・局所検索。定義を途中で切らない。Playersは企業・人物の名鑑で、最近の関連Eventと関係を入口にする。件数は能力・評価ではない。
- Atlas: 既存center=<entity-id>は最新版を解決し、旧版からの探索はexact ID+revisionを保持。最新可視Relationの正確な端点で近傍を取得。中心が主体/対象/自己の関係一覧、関係型・方向の絞り込み。近傍マップは各方向4語彙を名称順で表示し、一覧は8件ずつを初期表示・残りを展開可能。探索履歴は当該閲覧セッション最大10件。矢印は記録主体→対象の向きであり、因果の向きや関係強度を推定しない。
- Figure Library: 種別/根拠/局所検索、図版のmessage、参照レポート数、原寸・テキストの数値/関係・評価条件・SVG/PNG保存・版付き根拠。縮小サムネイルを精読画面として扱わない。
- 共通app.jsに可視exact recordの関連索引を保持し、exploration.cssで固有の表示を分離する。外部通信・知識IR・承認境界・既存リンクは不変。Readerとの回帰、5ビュー×6幅のDOMスモークを検証。図版SVGの幾何そのもの、Decision、全面アクセシビリティは後続。

## Pages distribution
ユーザーのPages反映依頼により公開版の手動デプロイ経路を追加。承認済み参照閉包と別階層の架空デモのみを出力する。実データのprivate preview、組織Overlay、候補PRは公開しない。公開設定とデプロイ実績は [Pages運用手順](../operations/github-pages.md) を参照。

## Reading Focus / public release
Overview leads with the latest standard report (fallback: latest collected report); the report list has explicit read links. Product routes default to a dedicated white reading workspace without the normal rail or global search. The sticky toolbar offers list return, opt-in exploration navigation, chapter and evidence jumps; chapter offsets account for the toolbar's actual height. The article DOM is retained while inspecting exact references. Existing five public navigation views, source status, figures and record revisions are unchanged. Build SHA is retained in the generated HTML payload for release verification, not rendered in the UI. The deployment is requested by a main-only explicit release marker, not arbitrary data changes.

## Relevance-first UI / v1.1
UI-31〜34の実装第一段階。概要から資産件数・観測分布を除去し、分布は専用の観測分布ビューに保持する。タイムラインの選択中の日付の再掲と主張件数、レポート行の図版・節数、精読の文字数、用語・プレイヤー一覧の内部版番号・関連件数、プレイヤーの装飾文字と重複導線、図版目録の根拠・参照レポート件数を通常表示から除く。検索・絞り込み結果件数、対象期間、レビュー状態、日付の種別、根拠と条件は維持。参照リンクはexact revisionを保持し、版番号は人間向けに「第n版」と示す。詳細ペインの内部ID・記録時刻、生成モデル・Manifest、配信build IDは折り畳みを含め閲覧UIに描画しない。Git・Actions・artifact・埋め込みデータで照合する。精読でもプレビュー範囲の注意を明示する。知識IR・payload・配信契約は変更しない。

## Visual grammar / v1.3
UI-35〜42の初期実装。固定SVGパス、分類タグ、Profileラベル、ステータス、適用済みのフィルタチップを共通化。公開5ビュー・Reader・Inspectorと共有する内部ビューへ適用。カテゴリ一覧は最大3、詳細は全件。公開境界・知識IR・既存参照・17px本文は維持。ブラウザスモークをCIに組み込み、認知時間・誤認・主観評価は未実測。

## Visual economy / v1.4
概要の入口を平面的な目次、レポート・辞典・名鑑を行区切り中心の白い紙面へ。重複するbreadcrumbと一般説明、収録のない目的別入口の空の一覧操作を除去。最新レポートの主操作と警告は維持。Readerは章内の連続同種ブロックを名前付きグループにし、原文・段落・参照・種別を保持。UI-43〜46。公開版と同じ範囲の生成物でBefore/Afterのキャプチャ・構造指標を収集する。データが異なる場合は比較しない。認知時間と読解品質の実測は未実施。

## Figure Reading Geometry / v1.5
Experienceの図版にtoken駆動の幾何を適用する。意味の保持、ノード・関係ラベルの折返し、型付き方向、ゼロ基準と元の値、必要時の原寸/全体表示。SVGとPNGは既存の安全な生成資産、図版の数値/関係表・条件・根拠は維持する。公開範囲とデータ正本は変更しない。

## Evidence on demand / v1.6
本文・Figの番号付き参照を保持し、記事末尾の集約一覧は一つの閉じたdetailsへ統合。exact revisionで重複排除し、描画済みFigを未引用の補助参照として再掲しない。実際に本文/図版に出現する番号だけを番号付き一覧とする。Sourceの直接参照と出典一覧を統合。空ならdetailsもツールバー入口も設けない。目次・章移動へは追加しない。ツールバーからdetailsを開いてフォーカスし、Inspectorは記事DOMと開閉状態を維持。知識IR・公開範囲・既存のstandalone rendererは変更しない。
