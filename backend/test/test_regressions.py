"""写真認識から再計算までの、不具合の再発防止テスト。"""
import io
import json

import pytest

from app import create_app
from app.mahjong_logic.analyzer import HandAnalysis
from app.mahjong_logic.fu import FuCalculator
from app.mahjong_logic.helpers import Call
from app.mahjong_logic.scorer import MahjongScorer
from app.mahjong_logic.yaku import YakuJudge


PINFU_HAND = ['1m', '2m', '3m', '4p', '5p', '6p',
              '5s', '6s', '7s', '2s', '2s', '2s', '3s', '4s']


def test_red_winning_tile_keeps_pinfu_and_counts_red_dora():
    hand = ['1m', '2m', '3m', '3p', '4p', '5pr',
            '6s', '7s', '8s', '7m', '8m', '9m', '2z', '2z']
    result = MahjongScorer(hand, [], agari_hai='5pr', is_tsumo=True,
                           bakaze='1z', jikaze='3z',
                           dora_indicators=['4p']).calculate()
    assert result['yaku'] == {'平和': 1, '門前清自摸和': 1, 'ドラ': 1, '赤ドラ': 1}
    assert result['fu'] == 20
    assert result['score']['total'] == 5200


@pytest.mark.parametrize('riichi_flag', ['is_riichi', 'is_double_riichi'])
def test_repeated_dora_indicators_and_ura(riichi_flag):
    result = MahjongScorer(
        PINFU_HAND, [], agari_hai='4s', is_tsumo=True,
        dora_indicators='3s, 3s', ura_dora_indicators=['1m'],
        **{riichi_flag: True},
    ).calculate()
    assert result['yaku']['ドラ'] == 2
    assert result['yaku']['裏ドラ'] == 1


def test_ura_dora_requires_riichi():
    scorer = MahjongScorer(PINFU_HAND, [], agari_hai='4s',
                           ura_dora_indicators='3s')
    assert scorer._count_dora() == (0, 0, 0)


def test_dora_does_not_supply_a_yaku():
    hand = ['1m', '2m', '3m', '4p', '5p', '6p', '7s', '8s', '9s',
            '2z', '2z', '2z', '5z', '5z']
    result = MahjongScorer(hand, [], agari_hai='5p', is_tsumo=False,
                           bakaze='1z', jikaze='3z',
                           dora_indicators='4z').calculate()
    assert result == {'error': '役がありません。'}


def test_open_red_pon_is_counted_once_and_remains_a_triplet():
    hand = ['5p', '5p', '5pr', '2m', '3m', '4m', '4s', '5s', '6s',
            '6m', '7m', '8m', '2p', '2p']
    call = Call('pon', ['5p', '5p', '5pr'])
    result = MahjongScorer(hand, [call], agari_hai='4m', is_menzen=True,
                           is_tsumo=True, dora_indicators='4p').calculate()
    assert result['yaku'] == {'断么九': 1, 'ドラ': 3, '赤ドラ': 1}
    assert result['fu'] == 30


def test_all_winning_tile_assignments_are_considered():
    # 123m と345m の両方に3mを割り当てられる。後者なら両面待ち。
    hand = ['1m', '2m', '3m', '3m', '4m', '5m', '4p', '5p', '6p',
            '6s', '7s', '8s', '2z', '2z']
    patterns = HandAnalysis(hand, [], '3m').agari_combinations
    assert {p['machi'] for p in patterns} == {'penchan', 'ryanmen'}
    result = MahjongScorer(hand, [], agari_hai='3m', is_tsumo=True,
                           bakaze='1z', jikaze='3z').calculate()
    assert result['yaku'] == {'平和': 1, '門前清自摸和': 1}
    assert result['fu'] == 20


def test_ron_on_a_sequence_does_not_open_an_existing_triplet():
    hand = ['2m', '3m', '4m', '3m', '3m', '3m', '6p', '6p', '6p',
            '8s', '8s', '8s', '1z', '1z']
    result = MahjongScorer(hand, [], agari_hai='3m', is_tsumo=False).calculate()
    assert result['yaku'] == {'三暗刻': 2}
    assert result['fu'] == 50


@pytest.mark.parametrize('wait', ['kanchan', 'penchan', 'tanki'])
def test_wait_fu_crosses_rounding_boundary(wait):
    analysis = {'mentsu': [['1z', '1z', '1z']], 'janto': '5z', 'machi': wait}
    assert FuCalculator(analysis, [], {}, {'is_tsumo': False}).calculate() == 50


@pytest.mark.parametrize('oya, tsumo, expected', [
    (False, False, {'total': 2600, 'payment_from_ron': 2600}),
    (True, False, {'total': 3500, 'payment_from_ron': 3500}),
    (False, True, {'total': 2600, 'payment_from_oya': 1200, 'payment_per_ko': 700}),
    (True, True, {'total': 3600, 'payment_per_ko': 1200}),
])
def test_honba_is_added_to_each_payment(oya, tsumo, expected):
    scorer = MahjongScorer([], [], is_oya=oya, is_tsumo=tsumo, renchan=2)
    score, _ = scorer._get_final_score(2, 30)
    assert score == expected


def test_double_yakuman_is_paid_twice_and_has_no_dora():
    hand = ['2m'] * 3 + ['4p'] * 3 + ['6s'] * 3 + ['8s'] * 3 + ['1z'] * 2
    result = MahjongScorer(hand, [], agari_hai='1z', is_tsumo=False,
                           dora_indicators='1m').calculate()
    assert result['yaku'] == {'四暗刻単騎': 26}
    assert result['fu'] == 0
    assert result['score']['total'] == 64000


def test_kazoe_yakuman_does_not_multiply_for_extra_dora():
    result = MahjongScorer(PINFU_HAND, [], agari_hai='4s', is_tsumo=True,
                           dora_indicators=['1s'] * 9).calculate()
    assert result['han'] >= 26
    assert result['fu'] == 20
    assert result['score']['total'] == 32000


def test_seven_pairs_gets_honitsu_riichi_and_dora():
    hand = [t for t in ['1m', '2m', '4m', '6m', '8m', '1z', '5z'] for _ in range(2)]
    result = MahjongScorer(hand, [], agari_hai='5z', is_riichi=True,
                           dora_indicators=['9m']).calculate()
    assert result['yaku'] == {'七対子': 2, '立直': 1, '混一色': 3, 'ドラ': 2}
    assert result['fu'] == 25


@pytest.mark.parametrize('hand, calls, agari', [
    (['1z', '1z'], [], '1z'),
    (PINFU_HAND[:-3], [], '4p'),
    (PINFU_HAND, [], '9m'),
    (PINFU_HAND, [Call('pon', ['5z'] * 3)], '4s'),
    (['9z'] + PINFU_HAND[1:], [], '4s'),
    (['5p'] * 4 + ['5pr'] + PINFU_HAND[:9], [], '1m'),
])
def test_invalid_hands_are_not_winning(hand, calls, agari):
    assert HandAnalysis(hand, calls, agari).agari_combinations == []


@pytest.mark.parametrize('kind, tiles', [
    ('chakan', ['1m'] * 4), ('pon', ['1m', '2m', '3m']),
    ('chi', ['1z', '2z', '3z']), ('chi', ['1m', '2p', '3s']),
    ('minkan', ['1m'] * 3), ([], ['1m'] * 3),
])
def test_invalid_calls_are_rejected(kind, tiles):
    with pytest.raises(ValueError):
        Call(kind, tiles)


@pytest.fixture
def client():
    return create_app().test_client()


def test_json_recalculation_uses_real_scorer(client):
    response = client.post('/api/calculate', json={'game_info': {
        'hand': PINFU_HAND, 'agari_hai': '4s', 'is_tsumo': True,
        'is_riichi': True, 'dora_indicators': '3s',
    }})
    assert response.status_code == 200
    assert response.json['data']['total'] == 5200
    assert response.json['data']['han'] == 4
    assert response.json['data']['fu'] == 20


@pytest.mark.parametrize('info', [
    None, [], 'invalid', {'hand': '1m'},
    {'hand': [None]}, {'hand': ['9z']}, {'dora_indicators': None},
    {'dora_indicators': ['bad']}, {'is_tsumo': 'false'},
    {'renchan': -1}, {'renchan': 1.5}, {'renchan': True},
    {'called_mentsu_list': None}, {'called_mentsu_list': [None]},
    {'called_mentsu_list': [{'type': [], 'tiles': '1m,1m,1m'}]},
    {'called_mentsu_list': [{'type': 'pon', 'tiles': '1m,2m,3m'}]},
    {'bakaze': '5z'}, {'agari_hai': '10m'},
])
def test_invalid_game_info_returns_400(client, info):
    if isinstance(info, dict):
        info = {'hand': PINFU_HAND, 'agari_hai': '4s', **info}
    response = client.post('/api/calculate', json={'game_info': info})
    assert response.status_code == 400
    assert response.json['status'] == 'error'


def test_malformed_json_returns_json_error(client):
    response = client.post('/api/calculate', data='{', content_type='application/json')
    assert response.status_code == 400
    assert response.json['status'] == 'error'


def test_multipart_and_json_produce_the_same_result(client, monkeypatch):
    monkeypatch.setattr('app.routes.detect_tiles', lambda image: PINFU_HAND)
    info = {'agari_hai': '4s', 'is_tsumo': True, 'is_riichi': True}
    photo_result = client.post('/api/calculate', data={
        'image': (io.BytesIO(b'image'), 'hand.jpg'), 'game_info': json.dumps(info),
    })
    json_result = client.post('/api/calculate', json={'game_info': {
        **info, 'hand': PINFU_HAND,
    }})
    assert photo_result.status_code == json_result.status_code == 200
    assert photo_result.json == json_result.json


def test_failed_scoring_preserves_hand_for_correction(client):
    response = client.post('/api/calculate', json={'game_info': {
        'hand': PINFU_HAND[:-1], 'agari_hai': '3s',
    }})
    assert response.status_code == 400
    assert sorted(response.json['hand']) == sorted(PINFU_HAND[:-1])


def test_pinfu_does_not_allow_triplets():
    analysis = {'type': 'normal', 'mentsu': [['2m', '3m', '4m'], ['5p'] * 3,
                ['6s', '7s', '8s'], ['1m', '2m', '3m']],
                'janto': '2p', 'machi': 'ryanmen'}
    assert '平和' not in YakuJudge(analysis, [], {}).check_all_yaku()


def test_green_hand_cannot_contain_nine_sou():
    hand = ['2s', '3s', '4s'] * 2 + ['6s'] * 3 + ['6z'] * 3 + ['9s'] * 2
    result = MahjongScorer(hand, [], agari_hai='9s', is_tsumo=True).calculate()
    assert '緑一色' not in result['yaku']


def test_open_hand_cannot_claim_ura_or_riichi():
    hand = ['5p'] * 3 + ['2m', '3m', '4m', '4s', '5s', '6s',
                         '6m', '7m', '8m', '2p', '2p']
    result = MahjongScorer(hand, [Call('pon', ['5p'] * 3)], agari_hai='4m',
                           is_riichi=True, is_ippatsu=True,
                           ura_dora_indicators='4p').calculate()
    assert result['yaku'] == {'断么九': 1}


def test_kokushi_pair_is_independent_of_winning_tile():
    hand = ['1m', '1m', '9m', '1p', '9p', '1s', '9s',
            '1z', '2z', '3z', '4z', '5z', '6z', '7z']
    patterns = HandAnalysis(hand, [], '9m').agari_combinations
    assert patterns[0]['janto'] == '1m'
    result = MahjongScorer(hand, [], agari_hai='9m').calculate()
    assert result['yaku'] == {'国士無双': 13}
    assert result['score']['total'] == 32000


def test_called_red_tile_must_be_present_in_photo():
    hand = ['5p'] * 3 + ['2m', '3m', '4m', '4s', '5s', '6s',
                         '6m', '7m', '8m', '2p', '2p']
    calls = [Call('pon', ['5p', '5p', '5pr'])]
    assert HandAnalysis(hand, calls, '4m').agari_combinations == []


def test_yakuman_combinations_stack():
    hand = ['1z'] * 3 + ['2z'] * 3 + ['3z'] * 3 + ['4z'] * 3 + ['5z'] * 2
    result = MahjongScorer(hand, [], agari_hai='5z', is_tsumo=False).calculate()
    assert result['yaku'] == {'大四喜': 26, '四暗刻単騎': 26, '字一色': 13}
    assert result['score']['total'] == 160000


def test_double_riichi_does_not_also_count_single_riichi():
    result = MahjongScorer(PINFU_HAND, [], agari_hai='4s',
                           is_riichi=True, is_double_riichi=True).calculate()
    assert result['yaku'] == {'ダブル立直': 2, '平和': 1}
