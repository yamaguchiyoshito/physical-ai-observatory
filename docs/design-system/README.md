# Knowledge Experience Design System v1.0
**Quiet Intelligence — One Visual Language.** UIは静かに、知識は豊かに表現する。

状態: 設計規範採用済み / Global Shell・Reader・Exploration・Reading Focus移行。2026-12-13。ExperienceのshellとFig配色を共通tokenから生成する。Readerの精読レイアウト・根拠導線・明示的Fig配置を実装。旧standalone renderer・Decisionビュー・Fig幾何は全面移行前。

## 正本と責務
| 領域 | Rule | 値・契約 |
|---|---|---|
| Concept / Brand | [brand](../../rules/brand.md), [design](../../rules/design.md) | [theme](../../design/themes/quiet-intelligence.json) |
| Reader / Editorial | [editorial](../../rules/editorial.md), [writing](../../rules/writing.md), [editions](../../rules/editions.md) | [presentation](../../config/presentation-contracts.json), profiles, edition-contracts |
| Color / Visual Grammar | [color](../../rules/color.md), [visualization](../../rules/visualization.md) | [primitive](../../design/tokens/primitives/color.json), [semantic](../../design/tokens/semantic/colors.json), [visualization](../../design/tokens/visualization/palettes.json) |
| Typography / Layout | [typography](../../rules/typography.md), [layout](../../rules/layout.md) | [typography](../../design/tokens/primitives/typography.json), [geometry](../../design/tokens/primitives/geometry.json) |
| Figure | [figure](../../rules/figure.md) | Figure IR（意味）と共通token（描画） |
| Interaction | [ux](../../rules/ux.md) | [presentation](../../config/presentation-contracts.json) |
| Quality | [accessibility](../../rules/accessibility.md) | CI規格検証、後続のブラウザ/人レビュー |

Ruleはprinciple、Tokenは値、Profileは変数、Edition Contractは必須文章構造、Presentation Contractは表示設計、Component/Pattern/Viewは実装。値の二重管理をしない。色の数を揃えることと視覚文法を揃えることを混同しない。

## 色
白/青/紫のブランドを主体に、Fig・データ可視化ではTeal/Sage/Ochre/Rose/Slate/Clayを追加可能。semantic・status・categorical・sequential・divergingの役割を分離。文字は原則ink。アクセシビリティ検証済みのforeground/backgroundペアだけを無検証で再利用できる。色覚特性に対する系列識別は実図で別途確認する。

## 読者とページ
既存5種類の主要Editionを認知目的に対応させ、日次標準と業務別Profileは保持する。Explorer/Reader/Comparison/Canvasの4パターンを採用。ナビはObserve/Read/Explore/Act。10ビューの用途はpresentation contract。正本の参照・レビュー状態・認可は変更しない。Figは明示的な本文対応がある場合のみ近傍配置。

## AI・再現性
registryのルールとthemeが指すファイルはprepareでManifestのconfig_filesへ固定され、agent-requestに同梱される。定期実行はpinned mainのregistryおよびAGENTSから規範を読む。既存のrun/Bundle/Receiptは変更しない。表示規格は新しい機械必須のProduct/Figure schemaではない。

## 移行順序と受入
1. Foundation: 規範・token・presentation契約・参照/contrastテスト（PR #10）。
2. Global Shell: 共通token解決、白いshell、検索、ナビ、レスポンシブ。共通Fig配色も接続する（今回）。旧standalone rendererは互換維持。
3. Reading: 独立Reader、Typography、出典、明示的Fig配置（今回）。
4. Exploration: 辞典・名鑑・時系列・Atlas、図版目録。
5. Decision: Radar・Business・Evidence。
6. Refinement: 10ビューの回帰・配色識別・キーボード・拡大・実表示、人レビュー。

各移行PRは色・余白・文字・意味・状態を確認する。既存のgreen runtime tokenは互換目的のみで、新規格との混在を解消するまでは未移行と表示する。実績のないWCAG適合、ユーザー理解、読み時間を宣言しない。公開・定期実行設定・社内Overlayの変更は対象外。

## Exploration実装（2026-12-13）
タイムライン、辞典、名鑑、知識アトラス、図版目録に固有の表示を実装。局所検索と分類、時点切替、関係方向・版、近傍マップ、原寸と根拠。共通トークンと既存の知識境界を保持する。DecisionとFig幾何の全面改修は後続。

## UI Design Guide / v1.6
[図解付きUI Design Guide](ui-design-guide.md) を人間向けの設計・レビュー入口とする。正式な [UI Design Rule](../../rules/ui-design.md) は54のID付き規範、既存の専門ルールと共通tokensを統合する。Figは説明用SVGであり、個別のデータレポートや実画面キャプチャではない。

最優先の表示原則は **Relevance before visibility**（UI-31〜34）。常時表示・必要時表示・UI外の技術記録・非表示を分ける。技術情報は折り畳みも含めて閲覧UIに設けない。

視覚言語はUI-35〜42に従い、分類タグ・Profile・状態・フィルタチップを分離し、共通SVGアイコンと役割別Tokenを利用する。人間による認知負荷の比較評価は別途実施する。

UI-43〜46で白い紙面・必要最小限の境界・知識種別の連続区間・同一条件のキャプチャ比較を規定する。認知負荷の主観評価は別途行う。

UI-47〜51とFigure Rule v2.1は図版の読解設計を規定する。ExperienceのFigure rendererは共通tokenに基づく幾何へ移行し、IR・既存のstandalone出力を維持する。

UI-52〜54で参照・出典の必要時開示を規定する。本文・Figの番号を保持し、集約一覧は単一の閉じたtoggle、重複・空欄・不要な見出しは除去する。
