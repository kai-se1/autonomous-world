# Ver.3 実装・検証報告

検証日：2026-11-17（日本時間）。Python 3.11.9 / Pygame 2.6.1 / Windows。

## 実装結果

オリジナルの32pxタイルと32×48pxの人間10人、待機・4方向歩行・採集・食事・休息・挨拶・探索のアニメーション、表情、行動アイコン、短時間の吹き出し、日本語の判断理由を実装しました。クリーム・木材・緑を使う観察UIに変更し、住民一覧、選択強調、追従、ドラッグ、ズーム、表示切替、ログの住民別・行動別絞り込みを追加しました。

名前と外見は表示専用のID対応です。AIの性格・目標と独立しています。建築・農業・交換・共同作業・人間関係・自由会話の機能や目的は表示に追加していません。

## 変更ファイル

| ファイル | 変更 |
|---|---|
| `autonomous_world/ui.py` | 観察画面、入力、タブ、ゲージ、表示用の更新予算、撮影・測定 |
| `autonomous_world/__main__.py` | 撮影・測定・初期速度・表示設定のCLI引数 |
| `autonomous_world/pixelart.py`（新規） | オリジナル地形・住民・道具・行動アイコン、最近傍拡大、キャッシュ |
| `autonomous_world/world_renderer.py`（新規） | 可視範囲描画、地面チャンク、岸、Y順、木の半透明化 |
| `autonomous_world/presentation.py`（新規） | 外見・名前、実行段階、表情、根拠付きテンプレート、旧ログの表示変換 |
| `autonomous_world/viewstate.py`（新規） | 座標補間、方向、判断時の表示用スナップショット、吹き出し、カメラ、設定 |
| `tests/test_presentation.py`（新規） | 11件の表示ロジック・互換性テスト |
| `tests/test_rendering.py`（新規） | 11件の描画・入力・状態不変性テスト |
| `tools/initial_preview.py`（新規） | 地形と10人の初期表示の記録 |
| `tools/run_checks.py`（新規） | 全テストのUTF-8ログ・JSON結果 |
| `tools/verify_visuals.py`（新規） | 実ウィンドウ・アニメ一覧の撮影、FPS測定 |
| `.gitignore` | 個別の表示設定を除外 |
| `README.md` / `VERIFICATION.md` | 起動・操作・設計・仕様・検証・制限 |
| `screenshots/` / `verification/` | スクリーンショットと測定結果 |

`model.py` / `ai.py` / `actions.py` / `simulation.py` / `pathfinding.py` / `persistence.py` は作業開始時のSHA-256と一致します。[照合結果](verification/core-unchanged.json)、[開始時ハッシュ](verification/core-hashes-baseline.json)。既存の `tests/test_simulation.py` 8件も変更していません。

## テスト

| 確認 | 結果・証跡 |
|---|---|
| 改修前の既存テスト | 8件成功 |
| 改修後の全テスト | **30件成功、失敗0・エラー0・スキップ0**。[JSON](verification/tests.json) / [全文ログ](verification/tests.txt) |
| 最終の表示修正後 | 新規22件を再実行して成功。[JSON](verification/visual-tests-final.json) / [ログ](verification/visual-tests-final.txt) |
| 10人の20,000ステップCLI実行 | 成功。Pygameをインポートせず、資源量と通行可能性を確認。[結果](verification/headless-20000.json) |
| 旧セーブ | 既存の `test-save.json`（128×128・10人・100ステップ）をロードし、保存し直したJSONが元と完全一致。[結果](verification/compatibility.json) |
| 改修前後の同一性 | seed=42、1,000ステップ後の全状態を改修前に記録したJSONと照合し完全一致。[結果](verification/compatibility.json) |
| 表示・速度の独立性 | GUI側で1倍・5倍・20倍の更新を実行し、ヘッドレスの全状態と比較して一致。更新予算で残ったステップを処理した後も一致 |
| 描画が世界を変更しない | 描画前後の全状態・乱数状態を比較して一致 |
| アニメーション | 7動作の各コマ、4歩行方向、4表情に画像差があることを検証。10人の画像もすべて異なる |
| 入力 | クリック選択、一覧選択、追従、ドラッグ、ズーム、リセット、表示切替、タブ、ログフィルター、リサイズ、停止をPygameイベントで検証 |
| 吹き出し・アイコン | 実行段階と一致、時間切れ、連続表示抑制、端への収まり、吹き出し同士と名前への重なり回避を検証 |
| 実ウィンドウ | SDL `windows` ドライバーで開き、Windows APIで可視状態を確認。描画画像を目視確認 |

全テストは164.372秒、別の20,000ステップCLIは148.175秒でした。この2つは並行実行したため、これらの所要時間は単独CPUベンチマークではありません。長時間テストとCLIの両方でゲーム内5,000秒（約83分）を進行しました。

## FPS測定

最適化後の実ウィンドウで、各330フレーム、最初の30フレームを除く300フレームを測定しました。測定時は他の長時間テストを止めています。1360×900、タイル32px、住民10人、アイコン・名前・吹き出し・ログ・追従をON。ソフトウェア描画で、上限30FPSです。

| 速度 | 平均FPS | 平均描画時間 | 平均処理時間 | 処理時間p95 |
|---|---:|---:|---:|---:|
| 1倍 | **29.74** | 9.341ms | 11.234ms | 20.106ms |
| 5倍 | **29.77** | 8.485ms | 13.606ms | 23.210ms |
| 20倍 | **29.61** | 9.027ms | 25.665ms | 34.587ms |

処理時間は更新・描画・画面転送を含み、待機時間は含みません。平均FPSはフレーム間の実時間から計算しています。[1倍](verification/window-1x.json) / [5倍](verification/window-5x.json) / [20倍](verification/window-20x.json)。最終表示修正後の追加起動結果は [final-window-smoke.json](verification/final-window-smoke.json)。

この環境で約30FPSを確認しました。指定のCore i5-10210U / RAM8GB / Intel UHDそのものの機種確認はできておらず、その構成での性能保証ではありません。20倍ではp95が33.3msを超えるフレームがあり、一時的に30FPSを下回ります。世界のステップを捨てずに処理待ちを残すため、負荷時は実時間の20倍より遅くなることがあります。

## スクリーンショット

地形と10人の初期表示を保存してから、残りの行動表示・観察UIを実装しました。

- [01 初期の地形と10人](screenshots/01-initial-terrain-residents.png)
- [03 全員の外見・アニメーション・表情](screenshots/03-animation-atlas.png)
- [04 実ウィンドウ・1倍](screenshots/04-window-1x.png) / [5倍](screenshots/04-window-5x.png) / [20倍](screenshots/04-window-20x.png)
- [05 イベント履歴](screenshots/05-history.png) / [数値判断ログ](screenshots/05-utility.png) / [住民一覧](screenshots/05-residents.png)
- [06 実際の移動に対応した吹き出し](screenshots/06-live-bubbles.png)
- [07 最終版の実ウィンドウ](screenshots/07-final-window.png)

画像はすべて実際のPygame描画です。アニメーション一覧だけは表示専用のポーズ見本で、動いている世界の状態を変更して作ったものではありません。実ウィンドウのテスト操作は自動イベントによる確認で、ユーザー本人による手動操作テストではありません。

## 未解決の制限

- 以前からの住民の重なりを維持しており、出発直後などに名前同士が密集することがあります。アイコンは名前に重ならない位置へ移し、吹き出しは配置できなければ控えます。
- 旧ログは選択スコアを小数3桁に丸めています。候補を特定できない場合は種類や対象を推測せず、一般的な表現にします。
- GUIの長時間連続運転、および30人・100人での性能測定は未実施です。人数増加は状態モデルと描画ループで扱えますが、外見は10種類を循環します。
- 日本語フォントがないOSでの表示、任意に破損した保存JSONの完全な検証は対象外です。
- 木材・石材の使い道、建築、農業、共同作業、交換、発展する人間関係、自由会話LLM、集落形成は未実装です。拡張用Protocolのみを残しています。
