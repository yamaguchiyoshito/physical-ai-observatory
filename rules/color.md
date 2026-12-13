# Color rule / v1.0.0
- 色はprimitive → brand/semantic → visualization → componentの順に解決する。正本は `design/tokens/primitives/color.json`、用途別参照は `design/tokens/semantic/colors.json` と `design/tokens/visualization/palettes.json`。
- UIは白・ニュートラルを面の主体（85%目安）、青系10%、紫系5%目安。比率はレイアウト制約ではない。サイドバーの全面強色塗り、装飾グラデーション、背景画像、常用シャドウは避ける。
- 青は操作・リンク・選択・根拠付き知識、紫は考察・探究の領域。リンクは下線等を併用。知識種類とレビュー状態は別属性。仮説をreviewしただけで事実へ変えない。
- UIのsemantic色は意味で固定し、Figのcategorical色は対象識別に割り当てる。一図内で同じ色に別の意味を割り当てない。競合する場合は色を変えるか形・ラベルを利用する。
- 成功・警告・エラーの色は機能状態に限定し、ブランドとして常用しない。通常カテゴリと同じ図に警告がある場合は赤/roseを警告専用とする。
- 淡い色は面・装飾境界。淡色地の小文字は原則ink、許可済みtext pair以外はコントラスト検証。Muted Inkは白背景限定。入力境界とフォーカスは専用トークン。
- 実際の色と組み合わせはaccessibility ruleに従う。色覚差、グレースケール、拡大時にラベル・形状・線種で識別できることを確認する。
