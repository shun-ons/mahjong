# 麻雀点数計算モジュール

## 入力と責務

公開インターフェースは `backend/app/mahjong_logic/scorer.py` の
`MahjongScorer(hand, called_mentsu, **game_state).calculate()`。

- `hand`: **和了牌・副露・槓の4枚すべてを含む**、写真内の全牌リスト。
  通常14枚、槓1組につき1枚増える。副露を別途足さない。
- `called_mentsu`: `Call` のリスト。種類は `pon`, `chi`, `minkan`, `kakan`。
  暗槓はここに含めず、手牌の4枚から解析する。
- `game_state.agari_hai`: 手牌内に存在する和了牌。赤牌なら赤牌表記で指定する。
- 牌表記: `1m`–`9m`, `1p`–`9p`, `1s`–`9s`, `1z`–`7z`。
  赤牌は `5mr`, `5pr`, `5sr`。
- `is_tsumo`, `is_oya`: ツモか、親か。省略時は `false`。
- `bakaze`, `jikaze`: 場風、自風。役牌・雀頭符の判定に使用する。
- `is_riichi`, `is_double_riichi`, `is_ippatsu`, `is_haitei`, `is_houtei`,
  `is_rinshan`, `is_chankan`, `is_tenhou`, `is_chiihou`: 状況役のフラグ。
- `dora_indicators`, `ura_dora_indicators`: **ドラそのものではなく表示牌**。
  牌のリスト、またはカンマ区切り文字列。重複表示牌は重ねて加算する。
- `renchan`: 本場数。ロンは1本場300点、ツモは各支払いに100点を加える。

門前かどうかは副露から計算する。入力の `is_menzen` は使用しない。

## 処理の流れ

1. `HandAnalysis` が赤牌を通常牌に正規化し、副露を一度取り除いて、
   4面子1雀頭・七対子・国士無双を解析する。
2. 通常形では、和了牌を割り当てられる各面子・雀頭ごとに解析結果を作る。
   和了牌を含む既存の刻子でも、順子でロンした場合は暗刻のまま扱う。
3. `YakuJudge.check_all_yaku()` がドラを除く役を返す。
   `FuCalculator.calculate()` が待ち・役牌雀頭・面子・和了方法の符を計算する。
4. 役がある場合だけ `MahjongScorer` がドラ・赤ドラ・裏ドラを加える。
   裏ドラは門前の立直・ダブル立直時のみ。役満にはドラを加えない。
5. 各解釈の支払額を比較し、最も高い結果を返す。

解析結果の `type` は `normal`, `chitoitsu`, `kokushi`。
通常形の `janto` は牌の文字列、`mentsu` は**副露を含む**全4面子。
`machi` は `ryanmen`, `kanchan`, `penchan`, `shanpon`, `tanki`。
`agari_mentsu_index` は和了牌を割り当てた面子の位置で、雀頭の場合は `None`。
七対子・国士無双の `mentsu` は全14枚の牌リスト。

## 出力

```python
{
    "yaku": {"立直": 1, "平和": 1},
    "han": 2,
    "fu": 30,
    "score_name": "",
    "score": {"total": 2000, "payment_from_ron": 2000},
}
```

ツモの支払詳細は `payment_from_oya`（子の和了時のみ）、`payment_per_ko`。
和了形でない場合や役なしの場合は `{"error": "..."}` を返す。
役満は13翻、既存のダブル役満判定は26翻として扱い、複合分も加算する。
数え役満はドラ込みの翻数が増えても1役満分とする。

## 現在の制約

暗槓は写真内の同じ牌4枚から推定する。暗槓の明示指定や、
責任払い・供託・ローカルルールの選択には対応していない。
状況役フラグは利用者が実際の対局状況に合わせて指定する。
