# Knowledge Experience — UI Design Guide v1.6

**Quiet Intelligence / One Visual Language**
静かな操作UI、豊かな知識表現。専門誌のように読め、辞典のように調べられ、アトラスのように関係を辿れる。

- 規範の正本: [UI Design Rule（UI-01〜54）](../../rules/ui-design.md)
- 共通値: [Design System](README.md) / [Presentation Contract](../../config/presentation-contracts.json)
- 対象: 2026-12-13時点のGlobal Shell・Reading Focus・Explorationと今後のビュー。参照commit: `dd71cc8f6d9a`。
- 以下のFigは設計を説明する模式図。スクリーンショットや実測のUX評価ではない。数値はTokenの現在値を説明しており、変更時はTokenを優先する。

## 0. 情報を載せる条件 — Relevance before visibility
**表示できる情報と、表示すべき情報は異なる。** 開発者の都合ではなく、ユーザーが今行っている理解・探索・検証・判断に必要かどうかで決める。

![Fig.09 情報の表示先を選ぶ](figures/ui-09-information-relevance.svg)

| 表示区分 | 具体例 |
|---|---|
| PRIMARY — 常時表示 | 記事タイトル、本文、必要な操作、重要な状態・条件 |
| ON_DEMAND — 必要時表示 | 根拠の詳細、正式な版、原寸図、追加の比較条件 |
| DIAGNOSTIC — 閲覧UI外で保持 | Git SHA、build ID、Manifest、生成モデル、内部ID、運用ログ |
| OMIT — 表示しない | 意味を持たない件数、重複見出し、内部事情の説明、装飾的な操作 |

同じ項目でも目的により表示区分は変わる。例えば検索結果件数は絞り込みの結果を理解するために有用だが、知識資産の総数を記事の本文やトップ画面に常設する必要はない。未承認・重要な不確実性・条件・出典を隠して誤解を生むことは許容しない。必要時開示は根拠への到達を守る手段である。技術情報は折り畳み・専用パネルを含め閲覧UIに設けず、Git・Actions・生成artifact等で確認する。図版目録の根拠件数・参照レポート件数、詳細ペインの内部ID・記録時刻・生成情報は表示しない。

実装レビューで「この項目を消すとユーザーの目的達成が何によって阻害されるか」を問う。具体的な答えがなければ表示しない。UI-31〜34。

## 1. 認知目的から設計する
画面の統一は画面を同じ形にすることではない。読者が何を認知するかを決め、それに最適な表示密度・情報構造・操作を選ぶ。Overviewは最新標準版（なければ最新収録レポート）を入口にする。資産件数は観測範囲を理解する目的に必要な場合のみ表示し、重要度や市場成長の代理指標にしない。

![Fig.01 認知目的と画面の対応](figures/ui-01-cognitive-purpose.svg)

| 認知目的 | 対応するUI | 読者の到達状態 |
|---|---|---|
| 把握 | 概要・Brief・Timeline | 何が変わったか分かる |
| 理解 | Academy・Reader・辞典 | 仕組みを説明できる |
| 探索 | 用語集・Players・Atlas | 関係と次の調査対象が分かる |
| 検証 | Research・根拠・図版 | 条件と出典を照合できる |
| 判断 | Executive・Business | 選択肢と検証条件が分かる |

公開Pagesのナビは概要・タイムライン・レポート・用語集・プレイヤーの5ビュー。全10ビューを提供する構成は別の閲覧構成。公開状態は[配信規則](../operations/github-pages.md)を参照。UI-01〜04、08、25。

## 2. UIとFigの色彩体系
白/ニュートラルを面の主体とし、青は操作・選択、紫は考察・探究の手掛かりとする。UIの色は少なく、Figは情報の分類に必要な拡張色を使う。

![Fig.02 UIとFigの共通色彩](figures/ui-02-color-language.svg)

| 役割 | 代表値 | 用途 |
|---|---|---|
| Paper / Mist | `#FFFFFF` / `#F7F8FC` | 紙面・背景 |
| Ink / Secondary Ink | `#253047` / `#53617A` | 本文・補足 |
| Clarity Blue | `#355BB5` | 操作・リンク・選択 |
| Inquiry Violet | `#6C559C` | 考察・探究 |
| Boundary / Control | `#DCE1EA` / `#7D899E` | 区切り・操作境界 |

85/10/5の色面積比は目安。図版の拡張8系列は分類・比較に使用し、紫=仮説といったsemanticの意味をカテゴリ配色へ持ち込まない。状態色・警告色は機能上の必要がある場面だけ。詳細: [Color](../../rules/color.md) / [Visualization](../../rules/visualization.md)。UI-10〜12。

## 3. 画面の構造と精読モード
閲覧領域を認知目的に合わせて選ぶ。Explorerは一覧・検索・短い詳細、Readerは連続する長文、Comparisonは同じ条件の比較、Canvasは関係構造を扱う。比較やCanvasを狭いカードに入れない。

![Fig.03 4レイアウトの責務](figures/ui-03-layout-patterns.svg)

Readerは独立した画面として、初期状態で左ナビと通常検索を隠す。本文中央、上部に戻る・探索メニュー・章移動・根拠のツールバー。明示操作で探索ナビを表示できる。

![Fig.04 精読モードと根拠確認](figures/ui-04-reading-focus.svg)

根拠を開く操作は画面遷移ではなく非モーダルInspector。本文のDOM、読んでいた位置、戻り先を保持する。固定ツールバーを越えて章の見出しへ移動する。UI-05〜09、18〜19。

## 4. 文字組・余白・画面密度
本文はreading_body（17px／1.8）、最大704px。全角35〜42字を目安とし、本文の意味を変えず読みやすい行を構成する。日常的な小文字は12px以上。

![Fig.05 TypographyとSpacing](figures/ui-05-type-space.svg)

| 役割 | 文字サイズ / 行高 | ウェイト |
|---|---|---|
| display | 40px / 1.2 | 600 |
| page_title | 32px / 1.35 | 600 |
| article_title | 28px / 1.45 | 600 |
| section | 22px / 1.45 | 600 |
| subheading | 18px / 1.5 | 600 |
| reading_body | 17px / 1.8 | 400 |
| ui_body | 14px / 1.6 | 400 |
| caption | 12px / 1.6 | 400 |
| figure_label | 14px / 1.4 | 400 |

余白は4 / 8 / 12 / 16 / 24 / 32 / 48 / 64pxの意味的なスケール。カードや見出しの前後に場当たり的な余白を置かない。密度の変更は一覧の要約量・行間隔に作用し、精読本文の可読性、版、状態、参照を変えない。UI-09、12〜15。

## 5. 操作・コンポーネント・状態
選ぶための一覧、読むための本文、確かめるための根拠を分離する。主要操作は動詞で示す。状態の文字ラベルを保持し、同種の操作は同じ位置・表現で提供する。

![Fig.06 レポート行と状態の設計](figures/ui-06-components.svg)

| コンポーネント | 役割 / 受入条件 |
|---|---|
| Nav item / Breadcrumb | 現在地、利用可能なビュー、選択状態 |
| Primary action / Text link | 主要操作、共有可能な遷移、明確な動詞 |
| Filter / Search | ラベル、条件、件数、解除、no-match |
| Report row | Profile・期間・状態・タイトル・精読リンク、要約は密度依存 |
| Reader toolbar | 戻る・探索メニュー・章移動・根拠、折返し・フォーカス |
| Citation / Inspector | 版付き参照、本文を保持、閉じる/フォーカス復帰 |
| Empty / Warning | 何が起きたか・理由/次の操作、状態の区別 |
| Figure frame | 図種・根拠・caption・原寸・テキスト表現・保存 |

状態はUIのために作り替えない。未承認のレポートを表示しても承認済みに見せない。UI-16〜20、26。

## 6. 本文・Fig・根拠を一つの読解単位にする
図は装飾ではなく認識を補助する資産。1図1メッセージ。Fig番号とタイトル、根拠種別、条件を伝え、必要なとき原寸・テキスト・根拠に戻る。章との対応は明示的な版付き配置のみ。対応が未指定なら巻末に置く。

![Fig.07 本文とFigure・根拠の接続](figures/ui-07-figure-evidence.svg)

UIとFigの共通視覚文法は、型、色、線、余白の使い方を統一すること。図の意味とデータはFigure IRが正本。実測値と概念図・仮説を区別する。Atlasは正確な端点・記録方向、Timelineは時点の種類を明示する。UI-21〜25。

## 7. 品質と変更レビュー
Design Systemは好みの表明だけでなく、実装判断・レビュー・回帰の共通基準である。規範値と実測結果を区別する。

![Fig.08 品質ゲート](figures/ui-08-quality-gate.svg)

| 確認領域 | 具体的な確認 |
|---|---|
| Tokens | 色、文字、余白、角丸の役割解決。未定義の個別値を増やさない |
| Contrast | 通常文字4.5:1、大きな文字3:1、必要な非テキスト境界3:1を基準に適用条件を確認 |
| Responsive | 320 / 390 / 768 / 1024 / 1440 / 1920px。不要なページ横スクロールを抑え、図表は局所スクロール |
| Interaction | キーボード、章ジャンプ、閉じる、戻る、条件解除、フォーカス復帰 |
| Figure | 表示時ラベル・条件・数値・線の意味、原寸/一覧、色覚・グレースケール |
| Knowledge | exact revision、未承認、参照閉包、可視範囲、CSP |
| Release | CI、配信commit、artifact、公開デプロイ、実URLの表示とartifactのbuild ID |

### UI変更PRの記載テンプレート
- 対象: View・Component・Rule ID
- 認知上の課題と改善理由
- 追加・残存項目の必要性、除去/統合/必要時開示へ移した項目（UI-31〜34）
- Before / After（同じデータ・同じ画面幅）
- 実際に検証した画面幅・操作・結果
- 未検証項目・例外理由・代替策
- 正本や公開範囲への影響、配信の有無

再現の入口: `python -m pytest -q`、`python -m observatory experience --preview --out build/ui-review`、`python -m scripts.check_experience_ui --site build/ui-review --chromium /path/to/chromium`（PlaywrightとChromiumが必要）。自動チェックをWCAG全面適合、読解効率や認知負荷改善の実測と混同しない。UI-26〜30。

## 8. 現行実装との距離
Global Shell、Reader/Reading Focus、Explorationの基本構造は実装済み。Decisionの個別ビュー、Fig幾何の全面改善、全ブラウザ/色覚/読み上げ/利用者評価は残課題。既存の個別寸法・重複CSSは本規範に沿って次の改修で整理する。規範と説明Figの追加はサイトのHTML/CSSやレコードを変更・再配信するものではない。

## 9. 視覚言語 — Read less UI, understand more knowledge
文字の量ではなく、意味を読み解く手間を減らす。アイコン・分類・Profile・状態・フィルタはそれぞれ異なる役割を持つ。実装値はTokenとPresentation Contractを正本にする。

![Fig.10 アイコンの文法](figures/ui-10-icon-grammar.svg)

ナビはアイコンと文字、閉じる・検索解除のみ単独アイコンを初期許容とする。外部CDNは使わない。UI-35/36。

![Fig.11 タグの文法](figures/ui-11-tag-grammar.svg)

カテゴリはニュートラル、Profileは青系、状態は補助記号＋文字、適用中のフィルタだけ解除可能なチップ。カテゴリ上限は一覧で3（詳細は全件）。DIAGNOSTICは一切表示しない。UI-37/38/40。

![Fig.12 情報の視覚階層](figures/ui-12-visual-hierarchy.svg)

レポート一覧ではProfileと期間、タイトルと要約、状態と操作を固定配置する。精読は本文を主役とし、知識種別の文字ラベルを維持する。UI-39/41。

![Fig.13 認知負荷の比較評価](figures/ui-13-cognitive-load.svg)

同じデータ・タスク・幅のBefore/Afterを比較し、認知時間と誤認を別々に測定する。CI成功は認知負荷改善の証拠ではない。UI-42。実装対応・測定手順・未検証事項は[視覚言語レビュー](ui-visual-grammar.md)参照。

## 10. 視覚的な静けさ — Visual economy
概要は最新の標準レポートを最初に読み、読解目的別の入口は平面的な目次として配置する。背景は白、境界は操作・警告・意味の分離に必要なものだけ。探索の一覧は外枠で囲まず、行間と行区切りで認識させる。重複する現在地や一般的な機能説明を除去する。

![Fig.14 視覚的な静けさ](figures/ui-14-visual-economy.svg)

精読では17px/1.8を維持し、章の余白を段落間より広くする。同じ知識種別が連続する場合のみラベルを集約し、段落と参照は保存する。警告と操作は弱めない。UI-43〜46。 [実装・比較レビュー](ui-quiet-reading.md) 参照。

## 11. 図版を読む順序 — Figure Reading Geometry
図はUIと同じ視覚言語で、構成要素の名前と役割、関係の方向と型、量と単位を分ける。情報の流れ・依存・因果・順序は型付きの矢印、関連・相関・比較は方向を推定せず矢印なし。意味の区別は色だけで行わない。ルーティングはIRのgridを保持する。

![Fig.15 図版の意味と幾何](figures/ui-15-figure-geometry.svg)

主ラベル16px・補助ラベル14px・値18pxを基準に、共通tokenでノードの高さと余白を計算する。定量図はゼロ基準と直接の数値・単位を保持する。色・罫線・凡例は認識に必要なものだけ。

![Fig.16 原寸・全体表示と定量図](figures/ui-16-figure-reading.svg)

精読は図版を原寸で表示する。幅が不足した場合のみ図版内スクロールと全体表示を提供し、縮小状態から原寸へ戻せる。図版そのものは一つだけ表示する。原寸・全体表示とも数値表、関係一覧、評価条件・根拠に到達できる。UI-47〜51。[実装・検証レビュー](ui-figure-geometry.md)参照。

## 12. 根拠の必要時開示 — Evidence on demand
本文とFigの番号付き参照は主張と根拠を直接結びつけるため通常表示。検証が目的のときは番号から正確な版へ移動する。記事末尾の「参照と根拠資料」「一次・二次情報源」は常設しない。必要な一覧を閉じた単一の「参照・出典」に統合する。重複を残すためのtoggleにしない。

| 区分 | 対象 |
|---|---|
| PRIMARY | 本文・Figの参照番号、重要な条件、状態・警告 |
| ON_DEMAND | 記事全体の番号付き参照・その他の参照・出典（必要な区分のみ） |
| OMIT | 重複するSource、描画済みFigの重複リンク、空見出し、参照件数、目次/章移動への重複登録 |
| DIAGNOSTIC | 技術情報は閲覧UI外 |

出典は版単位で重複排除。出典種別・発行元・公開日・元URLと版・状態は必要時に確認できる。出典一覧がない場合はtoggleも到達操作も作らない。UI-52〜54。[実装レビュー](ui-evidence-disclosure.md)参照。
