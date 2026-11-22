# Autonomous World — こもれびの谷（横視点版）

住民2人と犬・猫が、自分で採集・増築・料理・食事・交流・休息をする小さな生活シミュレーターです。屋外は横視点、家をクリックすると屋根のない斜め俯瞰の室内を観察できます。場所を切り替えても同じ世界の時間と生活が続きます。

![横視点の屋外](screenshots/sideview/outdoor.png)
![小屋の室内](screenshots/sideview/cooking.png)

## 起動

このフォルダーの **run.bat** をダブルクリックします。**run-cozy-demo.bat** は住民が自然に料理を始めた時点から開始します。画面の家をクリックして室内を見てください。

```powershell
.\.runtime\python\python.exe -m autonomous_world.sideview
.\.runtime\python\python.exe -m autonomous_world.sideview --demo
.\.runtime\python\python.exe -m autonomous_world.sideview --load sideview-save.json
.\.runtime\python\python.exe -m autonomous_world.sideview --headless --ticks 20000 --save verification/sideview/check-save.json
```

同梱Pythonがない環境では、Python 3.11以上で `python -m pip install -r requirements.txt` を実行してください。同梱ランタイムはGitには含みません。

## 操作

| 操作 | 内容 |
|---|---|
| 家をクリック | 屋根なし室内を観察 |
| 外へ戻る／Esc | 元の屋外カメラ位置・倍率へ戻る |
| 住民をクリック | 状態・理由・判断値を表示 |
| Tab | 情報パネルを開閉。履歴ボタンで最近の行動 |
| F | 選択住民へ追従。入室時は追従するか選択 |
| 地面をドラッグ／右・中ドラッグ | 屋外カメラ移動 |
| ホイール | 拡大・縮小（最近傍補間） |
| Space | 一時停止／再開 |
| 1／2／3 | 1倍／5倍／20倍 |
| F5／F9 | 新形式で保存／読込 |
| A | BGM・環境音・生活音の音量と消音 |
| Home | 拠点周辺の初期表示へ戻る |

## 冬の家具

室内で画面上部の「家具」を押すと家具メニューが開きます。共有倉庫に木材があれば、本棚（木材4）、ランプ（木材2）、鉢植え（木材3）をそれぞれ選んで製作し、壁際へ設置できます。各家具は1個ずつ設置でき、住民の通路を塞ぎません。

快適さは家具なしで50、1種類増えるごとに10上がり、最大80です。家具を設置すると住民は家具のそばでも休み、休息時の快適さの回復が早くなります。家具は横視点版のセーブに保存され、以前の横視点版セーブも読み込めます。

## 保存と旧版

横視点版は `sideview-save.json` を使います。形式名は `autonomous-world-sideview`、バージョン1です。

**旧版v1〜v4とは互換性がありません。旧セーブへの上書きは拒否します。** 地形・室内・位置の意味が変わるため、自動移行はしていません。旧版のコードとデータはそのまま残し、**run-legacy.bat** から開けます。

```powershell
.\run-legacy.bat --load world-save.json
```

## 検証と実装範囲

[今回の変更・検証・既知の問題](SIDEVIEW_REPORT.md) を参照してください。音源は既存の無料録音素材とオリジナル曲を使用し、[クレジット](AUDIO_CREDITS.md)を引き継いでいます。ゲーム実行時の通信・外部APIは不要です。

```powershell
.\.runtime\python\python.exe tools/run_checks.py --output verification/sideview/final-tests --pattern test_sideview.py
.\.runtime\python\python.exe tools/verify_sideview.py
```

現在は小屋1棟・住民2人に絞った最初のプレイ可能版です。自由な建築配置、複数の家、家具カタログ、農業、天候、深い人間関係は未実装です。
