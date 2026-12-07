# 点数計算API

`POST /api/calculate` は写真の認識と、認識結果を修正した後の再計算に対応する。

## 写真から計算

`multipart/form-data` で送る。

| キー | 内容 |
| --- | --- |
| `image` | 画像ファイル。JPEG、PNG、HEICなど |
| `game_info` | 対局情報のJSON文字列 |

`game_info` の例:

```json
{
  "agari_hai": "4s",
  "is_tsumo": true,
  "is_oya": false,
  "is_riichi": true,
  "bakaze": "1z",
  "jikaze": "2z",
  "dora_indicators": "3s",
  "ura_dora_indicators": [],
  "renchan": 0,
  "called_mentsu_list": []
}
```

副露の例は `{"type": "pon", "tiles": "5z,5z,5z"}`。
前後の空白を除去し、種類と牌の組み合わせを検証する。
写真には副露と和了牌を含め、槓は4枚すべてを写す。

## 手牌を修正して再計算

`Content-Type: application/json` で
`{"game_info": { ...対局情報..., "hand": [ ...全牌... ] }}` を送る。
この形式では画像認識モデルを読み込まない。
手牌や表示牌の詳細な契約は [麻雀計算仕様](mahjong_logic_design.md) を参照。

## 応答

成功時はHTTP 200。

```json
{
  "status": "success",
  "data": {
    "hand": ["1m", "2m", "3m", "4p", "5p", "6p", "2s", "2s", "2s", "3s", "4s", "5s", "6s", "7s"],
    "yaku": ["平和", "門前清自摸和", "立直", "ドラ"],
    "han": 4,
    "fu": 20,
    "score_name": "",
    "called_mentsu": [],
    "total": 5200,
    "payment_from_oya": 2600,
    "payment_per_ko": 1300
  }
}
```

合計点は `data.total`。ロンでは `payment_from_ron` を返す。
役一覧 `data.yaku` は役名の文字列リスト。

入力不正・牌検出なし・和了形でない・役なしはHTTP 400。
`{"status": "error", "message": "..."}` を返し、
計算できなかった認識結果がある場合はトップレベルの `hand` も返す。
画面はこの手牌を編集してJSON形式で再送できる。
モデルファイルの欠落など、サーバー側の異常はHTTP 500。
