# mahjong

## 使用技術一覧

<img src="https://img.shields.io/badge/-Vue.js-4FC08D.svg?logo=vue.js&style=plastic">
<img src="https://img.shields.io/badge/-Python-3776AB.svg?logo=python&style=plastic">
<img src="https://img.shields.io/badge/-Ubuntu-E95420.svg?logo=ubuntu&style=plastic">



## 目次

1. [プロジェクトについて](#プロジェクトについて)
2. [開発環境](#開発環境)
3. [実行方法](#実行方法)
4. [トラブルシューティング](#トラブルシューティング)

## プロジェクトについて
黒い麻雀牌の和了牌の画像から得点を計算するプログラムです。
画像認識にはYOLOを用いています。

## 開発環境
- **CPU:** 12th Gen Intel(R) Core(TM) i5-12400
- **GPU:** NVIDIA GeForce RTX 3060
- **Memory:** 16GB RAM
- **OS:** Ubuntu 24.04.3 LTS
- **CUDA version:** 13.0

PythonとVueで使用するライブラリ等は[requrements.txt](backend/requirements.txt)を参照してください。

## 実行方法
- Dockerのビルド方法
```sh
chmod +x docker_build.sh # 初回のみ.
sh docker_build.sh
```

- アプリケーションの起動方法
```sh
chmod +x run.sh  # 初回のみ.
sh run.sh
```

- アプリケーションの終了方法
```sh
chmod +x docker_stop.sh  # 初回のみ.
sh docker_stop.sh
```

- データセットのダウンロード方法
```sh
curl -L "https://app.roboflow.com/ds/CKT3me5L4k?key=g9RQEWzW6m" > roboflow.zip; unzip roboflow.zip -d ml/data; rm roboflow.zip
```

## トラブルシューティング
現在作成中.
運用中に不具合が生じた場合,ここに対策法を記述します.

## ローカルでの起動とテスト

Pythonの依存関係は `backend/requirements.txt`、画面側は
`frontend/package.json` を参照してください。

```sh
python3 backend/run.py  # API: http://localhost:8000
cd frontend
npm install
npm run dev            # /api は8000番ポートへ転送
```

バックエンドの依存関係を導入した環境で、リポジトリのルートから実行します。
`test_server.py` は手動確認用サーバーで、Flask-Corsを使用します。

```sh
python3 -m pip install pytest pytest-mock Flask-Cors
python3 -m pytest backend/test -q
npm --prefix frontend run build
```

手牌写真には和了牌・副露・槓の4枚すべてを含めてください。
ドラ欄には**ドラ表示牌**を入力します（例: `3s` を指定すると `4s` がドラ）。
学習済みモデルの配置と入力仕様は
[認識仕様](docs/recognition_design.md)、
[API仕様](docs/route_design.md)、
[計算仕様](docs/mahjong_logic_design.md) を参照してください。
