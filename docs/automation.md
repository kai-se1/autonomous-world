# Issueを使ったCodex実行

このワークフローは、kai-se1 がIssueに codex-ready を付けたときに実行します。Issue本文は仕様データとして渡します。GitHub操作はランナー側で行い、Codexから認証情報とGitメタデータを切り離します。PRの作成までを行い、マージはしません。

## 準備

1. [GitHub公式手順](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners)でWindows用セルフホストランナーをこのリポジトリに登録し、autonomous-world ラベルを付けます。ランナーは専用環境で起動してください。
2. ランナーを起動するユーザーで、Codex CLIにChatGPTでログインし、MXCが使えること、Git、gh、Python 3.11とpygameが利用できることを確認します。gh をPATHに含め、AUTONOMOUS_WORLD_CODEX_EXE にCodex CLIの実行ファイルの絶対パスを設定します。
3. ランナー起動前に、既存Python環境のディレクトリを AUTONOMOUS_WORLD_PYTHON_HOME に設定します。python.exe とpygameが必要です。これはプロセス環境変数であり、システム設定の変更は不要です。
4. リポジトリで Pythonで automation/issue_worker.py --start-session を実行します。続けてランナーを手動起動します。セッションは3時間または3件で停止します。3時間の上限まで45分未満の場合は新しいIssueを開始しません。セッションはユーザープロファイル下の .autonomous-world-worker\session.json に保存され、ジョブ開始時にランナーが一時フォルダを空にしても残ります。保存場所は AUTONOMOUS_WORLD_SESSION_HOME で変更できます。RUNNER_TEMP の手動設定は不要です。
5. 前回の実行が中断された場合、.autonomous-world-worker\session.json の running が残ります。実際の子プロセスとGitHubのPR・ブランチを確認し、重複実行の危険がなくなった後に手動で復旧してください。

## 確認方法

ワークフローは既定ブランチへの反映後にIssueイベントで起動します。コード変更が不要な確認用Issueを作り、所有者 kai-se1 が codex-ready を付けてActionsのログとIssueコメントを確認してください。コード変更がない場合、テスト結果をIssueへ返し、PRは作りません。

安全上、他人やBotだけがラベルを付けたイベントは実行しません。実行中の重複はGitHub Actionsのconcurrencyで直列化し、同じセッションで同じIssueを繰り返し実行しません。

## 制限と停止

ランナーは自動起動に登録しません。停止はランナーのコンソールでCtrl+Cを押し、実行中の子プロセスも終了したことを確認します。タイムアウト時は子プロセスを終了します。

既存PRへの修正依頼、独立した履歴・朝の結果一覧は未実装です。正式な無人運転の前に、実ランナーで停止、時間切れ、再起動、競合、認証切れを検証してください。