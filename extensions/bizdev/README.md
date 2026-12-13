# BizDev Intelligence extension

実装: `python -m observatory.bizdev`。設計は [governance-and-bizdev](../../docs/architecture/governance-and-bizdev.md) と [bizdev-intelligence](../../docs/architecture/bizdev-intelligence.md)。

- `config.json`: フェーズ・確認項目・役割・責任の既定値。会社の実際の評価基準ではない。
- `stakeholder-plan.schema.json`: 承認済み環境で作成する機会の役割・責任記録の契約。
- `templates/`: 人やAIが補足する成果物のテンプレート。
- `examples/bizdev/`: 固定日の架空Overlayによる検証。正本ではない。

この個人リポジトリに実際の組織データを置かない。CLIは読み取り専用レビューを生成するだけで、連絡、予算、決裁、公開、機会の状態変更をしない。Core、定期タスク、Knowledge Experienceとは独立。
