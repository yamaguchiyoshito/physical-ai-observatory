# ADR-0002: Quiet Intelligence / shared visual language
Status: accepted (design foundation), implementation migration pending
Date: 2026-12-13

## Decision
白・青・紫を主軸にvivia.から独立する。UIはブランド色を限定し、Fig/データ可視化は同じprimitiveから情報識別用の拡張paletteを解決する。意味の色とカテゴリの色を分離する。文字組・余白・線・形状・情報階層・読者別表現を共通規範で管理する。

## Alternatives
青紫のみを全図に強制すると複雑な技術構造や比較が読みづらくなる。Figに任意色を許すと情報間の関係とブランドが不統一になる。既存green tokenの即時差し替えは、ハードコードされたCSSや描画規則と衝突し部分的な改変になる。

## Consequences
新規格をManifestとSkillで参照。既存描画は移行時まで互換維持。Figure IR/Record Schema/Edition Contractは変更しない。実図の識別性・実ブラウザ・人の評価は後続の移行で検証する。
