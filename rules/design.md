# Design / v2.2.0
## 共通原則
- Relevance before visibility。読者の現在の目的に必要な情報だけを表示する。表示先は UI-31〜34 に従う。開発/監査情報は折り畳みを含め閲覧UIに描画しない。無関係な数値・重複情報も除去する。
- Quiet Intelligence。知識が主役。文字・図・数値・関係・根拠の優先順位を明確にする。
- Ruleは原則と禁止事項、Tokenは値、Profileは読者と目的、Edition Contractは文章構造、Presentation Contractは表現、Componentは実装、Patternは組み合わせ、Viewは認知体験を管理する。
- UIとFigはprimitive・semantic・typography・geometryを共有し、Fig/可視化領域だけcategorical/sequential/divergingを拡張する。詳細はcolor/visualization/typography/layout/ux/accessibility rules。
- 同じ種類の情報には同じ表示文法を使う。ただし辞典、記事、地図、台帳を同じカードグリッドに均質化しない。
- ブランド色・知識の意味・レビュー状態・比較カテゴリを独立させる。色以外の識別手段を必ず確保する。
- UIおよびFigの値は `design/themes/quiet-intelligence.json` が指す規格から解決する。各rendererへの重複定義を禁止する（既存rendererの移行は別PR）。SVGを描画交換形式とし必要に応じてPNG化する。意味の正本はFigure IR。
- 外部フォント/CDN依存なし。モバイルで不要な横スクロールを抑制し、実際の視認性を確認する。

## 移行境界
Knowledge Experienceの共通シェル・Fig配色は新規格へ移行済み。旧renderer専用の `design/tokens.json` は互換資産として維持する。Reader・Reading Focus・Explorationの基本構造は実装済み。Decision、Fig幾何、全面アクセシビリティは段階的に移行する。正本record、版・公開承認、既存リンクは保持する。

## UI実装規範
`rules/ui-design.md`（UI-01〜34）をUI変更時の受入基準とする。図解付きガイド `docs/design-system/ui-design-guide.md` は人間向けの説明。数値は共通tokenを正本とし、規範の採用を現行の全面適合とみなさない。
