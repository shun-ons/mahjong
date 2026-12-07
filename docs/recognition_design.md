# 牌認識

`backend/app/services/recognition_service.py` の `detect_tiles(image_data)` が
`ml/recognition.py` の `analyze_hand_from_image(image_data, model_path)` を呼ぶ。
戻り値は牌表記のリスト。和了牌の位置や副露の区切りは自動判定しない。

## モデル

プロジェクトルートを基準に、次の順で学習済みモデルを探す。

1. `runs/detect/mahjong_train_v3/weights/best.pt`
2. `runs/detect/mahjong_train/weights/best.pt`

どちらもなければ `FileNotFoundError`。一般物体検出用のYOLOモデルでは
麻雀牌を認識できないため、`yolov8m.pt` への代替は行わない。
Dockerでは `run.sh` がホストの `runs` を `/app/runs` に読み取り専用でマウントする。

画像認識に必要なライブラリは `detect_tiles()` の呼び出し時に読み込む。
手牌を指定するJSON再計算では、これらのライブラリやモデルは不要。

## 入力と結果

Pillowで画像を開き、EXIFの向きを適用してRGBへ変換する。
`pillow_heif.register_heif_opener()` によりHEIC形式も読み込む。
画像の解析に失敗した場合は `ValueError` を返す。

推論結果のクラスIDは **`model.names` のクラス名を経由して** 牌表記へ変換する。
学習データのクラス順は `ml/data/data.yaml` にあり、
萬子・筒子・索子の順に単純な連番で並んでいるわけではない。
許可されるクラス名は `1m`–`9m`, `1p`–`9p`, `1s`–`9s`,
`1z`–`7z`, `5mr`, `5pr`, `5sr`。未知のクラスは除外する。

検出結果はソート前の牌リストとして返す。有効な牌が一枚もなければ
サービスが `NoTilesDetectedError` を発生させ、APIはHTTP 400を返す。
認識結果が和了形でない場合も、画面上で牌を修正して再計算できる。
