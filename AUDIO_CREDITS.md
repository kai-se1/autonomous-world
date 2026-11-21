# 音源・ライセンス

実行時はオフラインです。有料サービスは使用していません。

| 用途 | 配布元・作者 | ライセンス |
|---|---|---|
| ピアノの録音サンプル | [Meta Piano / Meta Open Sound](https://github.com/facebookincubator/Meta-open-sound/tree/main/systems/instruments/meta-piano) | CC0 |
| 足音、扉、衣擦れ、犬、食器、木、水、風、雨 | [Meta / Oculus Audio Pack](https://github.com/facebookincubator/Meta-open-sound/tree/main/corpora/oculus-audio-pack) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 暖炉の実録ループ | [PagDev — Fireplace Sound Loop](https://opengameart.org/content/fireplace-sound-loop) | CC0 |
| 猫の鳴き声・喉鳴らし | [Kerzoven — Cat Purr & Meow](https://opengameart.org/content/cat-purr-meow) | CC0 |

原音と配布元ライセンスは `assets/audio/source`、使用ファイル一覧は `assets/audio/source-manifest.json` に収録しています。

朝・昼・夕方・夜の旋律と伴奏はこのプロジェクト用のオリジナルです。実録ピアノの音程別サンプルを使い、音量、余韻、フェードを調整しています。既存曲の旋律は使用していません。

生活音は原音から切り出し、減衰、音量調整、ループ端のクロスフェードを行いました。風は鳥声を抑えるフィルターを使用。煮込み音は水の泡の録音、包丁音は小さな木の衝撃音、盛り付けは食器の録音を加工した表現です。実際のシチューや調理を収録したものではありません。

再生成: `.runtime\python\python.exe tools\build_audio.py`。通常起動時の生成や通信は不要です。
