# 梟の里：ヒナと成鳥のスプライト

有料・外部素材を使っていないオリジナルアートです。ヒナは丸い綿毛、成鳥は耳羽と重なった風切羽。目の色と顔盤の形を両方に残しています。

- `assets/fukurou/chick.png` と `adult.png` は透過RGBAで192×144 px。48 px角のセルで4列×3行。
- 左から羽の動き4コマ（基準5コマ/秒）。上から目を開けた状態、まばたき、なでられて喜ぶ表情。セル左上は `(48×列, 48×行)`、足元は各セルの y=44。
- `python fukurou_sprite_art.py --generate --output <空フォルダー>` で再生成できます。卵と若鳥は従来の絵です。餌やりは既存の跳ねる動きで、専用の食事コマはまだありません。
- Windowsで今すぐ表示を確認するなら、ランチャーを `run-fukurou.bat --stage chick --smoke-frames 120` または `--stage adult --smoke-frames 120` 付きで起動できます。この確認モードは手元のセーブを更新しません。

| ヒナ | 成鳥 |
| --- | --- |
| ![ヒナの画面](fukurou-previews/chick-preview.png) | ![成鳥の画面](fukurou-previews/adult-preview.png) |
