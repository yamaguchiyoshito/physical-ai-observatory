# GitHub setup

リポジトリ候補: `yamaguchiyoshito/physical-ai-observatory`（新規private）。既存repoを上書きしない。GitHub CLIがインストール済み・認証済みの環境で以下を実行する。

```bash
cd physical-ai-observatory
# 先に README のテストを実行
# gh auth status で対象アカウント確認
# git初期化からprivate repo作成まで:
bash scripts/bootstrap-github.sh yamaguchiyoshito/physical-ai-observatory
```

このスクリプトはremoteが存在する場合や同名repoが見つかる場合は停止し、既存repoを上書きしない。新規repoへの初回pushを行う。`gh repo create`が権限不足の場合はGitHub Webで空のprivate repo（README等の初期化なし）を作り、ローカルの `git remote add origin <actual-url>`、`git push -u origin main` を実行する。

CIが成功したら、main保護、PR必須・レビュー、Actions制限を設定。GitHub Pagesは別途ユーザーが設定する。公開版専用の [Pages運用手順](github-pages.md) に従い、private previewを配信しない。GitHub ActionsのPrepareは `workflow_dispatch` で実行しartifactのmanifest/requestを確認。スケジュールを使用するならRepo variablesの `OBSERVATORY_SCHEDULE_ENABLED=true` を設定する。GitHub ActionsのcronはUTC、実行時刻の遅延あり。ChatGPTタスクからのread/writeの疎通試験と権限確認を行うまでは、既存タスクの変更や自動書込を行わない。AI用のmanifestをGitHub上で永続化し、手動でChatGPTへ読み込ませる方法でも開始できる。
