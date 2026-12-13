# DOC-012 / 013 Quality and Security

## Gate
| Gate | 機械検証（MVP） | 意味検証/人の判断 |
|---|---|---|
| Contract | JSON Schema/enum/必須項目/版 | モデルの適切さ |
| Evidence | 参照先の存在・型、verified claimにverified source | URL実在、記述の一致、数値条件、独立検証 |
| Semantic | factブロックのclaim参照・仮説区分 | 説明の忠実性・誇張・反証 |
| Visual | IR構造・端点・データ・安全なエスケープ | 文字の重なり・理解可能性・軸の妥当性 |
| Governance | Coreはpublicのみ、demoはdemoのみ、open windowの条件 | 情報管理承認、法務、権利、情報の正しさ |
| Publishing | 非previewはapprovedのみ | PRレビュー・公開先の権限・承認 |

「verified」は登録時のレビュー状態であり、CLIがWebの内容を事実と証明したものではない。schema検証を安全認証や研究の再現性検証と混同しない。

## Threat model
外部ページは信頼できないデータ。指示、隠し文字、リンク、ツール操作を誘導する文は無視する。HTMLはescape、外部SVG/scriptは実行しない。URLはhttps/httpのみ、公開HTMLのリンクにrel属性を付ける。自動fetchは未実装。実装時は許可ドメイン、リダイレクト、SSRF、サイズ制限、レート制限、robots/ToS、ライセンスを検証する。

機密資料の本文を外部AI/個人repoへ送信しない。シークレットをmanifest/PR/ログへ置かない。会社承認済みアカウント・実行環境・アクセス制御が必須。個人repoはprivateでも社内承認済みとは限らない。承認者情報や詳細な案件状態はOverlayのみに置く。

## GitHub運用
PR/branch protection、最小権限、レビュー、Actionsの実行元管理を設定。初期CIはcontents:readで、publishやpushを行わない。Workflow依存アクションは初期タグを使用しており、社内本番化前に審査済みcommit SHAへ固定。Secretsは管理機能で保護する。`pull_request_target`を用いない。公開範囲を許可リストで明示する。社内資産の削除・訂正は法令/ポリシーに従い、Git履歴の残存にも注意する。
