"""画像認識と、修正済み手牌からの点数再計算を受け付ける。"""
import json

from flask import Blueprint, current_app, jsonify, request
from flask.wrappers import Response
from werkzeug.exceptions import BadRequest

from .mahjong_logic.helpers import Call, Tile, VALID_TILES
from .mahjong_logic.scorer import MahjongScorer
from .services.recognition_service import NoTilesDetectedError, detect_tiles


api = Blueprint('api', __name__)


@api.route('/calculate', methods=['POST'])
def calculate_score_endpoint() -> tuple[Response, int]:
    """画像または牌リストと対局情報を検証し、点数をJSONで返す。"""
    try:
        try:
            if request.is_json:
                payload = request.get_json()
                if not isinstance(payload, dict) or 'game_info' not in payload:
                    raise ValueError('「対局情報」がリクエストに含まれていません。')
                game_info = payload['game_info']
            else:
                if 'image' not in request.files:
                    raise ValueError('「画像ファイル」がリクエストに含まれていません。')
                if 'game_info' not in request.form:
                    raise ValueError('「対局情報」がリクエストに含まれていません。')
                if not request.files['image'].filename:
                    raise ValueError('画像ファイルが選択されていません。')
                game_info = json.loads(request.form['game_info'])

            if not isinstance(game_info, dict):
                raise ValueError('対局情報はJSONオブジェクトで指定してください。')
            game_info = game_info.copy()
            for key, value in game_info.items():
                if key.startswith('is_') and not isinstance(value, bool):
                    raise ValueError(f'{key} は真偽値で指定してください。')
            honba = game_info.get('renchan', 0)
            if type(honba) is not int or honba < 0:
                raise ValueError('本場は0以上の整数で指定してください。')
            for key in ('bakaze', 'jikaze'):
                if key in game_info and game_info[key] not in ('1z', '2z', '3z', '4z'):
                    raise ValueError('場風・自風の表記が正しくありません。')
            agari_hai = game_info.get('agari_hai')
            if not isinstance(agari_hai, str) or agari_hai not in VALID_TILES:
                raise ValueError('和了牌の表記が正しくありません。')
            for key in ('dora_indicators', 'ura_dora_indicators'):
                indicators = game_info.get(key, [])
                if isinstance(indicators, str):
                    indicators = [t.strip() for t in indicators.split(',') if t.strip()]
                if not isinstance(indicators, list) or any(
                    not isinstance(t, str) or t not in VALID_TILES for t in indicators
                ):
                    raise ValueError('ドラ表示牌の表記が正しくありません。')
                game_info[key] = indicators

            calls = game_info.pop('called_mentsu_list', [])
            if not isinstance(calls, list) or len(calls) > 4:
                raise ValueError('鳴き面子は4組以下のリストで指定してください。')
            called_mentsu = []
            for call in calls:
                if not isinstance(call, dict) or not isinstance(call.get('tiles'), str):
                    raise ValueError('鳴き牌はカンマ区切りで指定してください。')
                called_mentsu.append(Call(
                    call.get('type'), [t.strip() for t in call['tiles'].split(',')]
                ))
            # 門前かどうかは副露から計算する。
            game_info.pop('is_menzen', None)
            if 'called_mentsu' in game_info:
                raise ValueError('副露は called_mentsu_list で指定してください。')
            if request.is_json:
                if 'hand' not in game_info:
                    raise ValueError('「手牌」が対局情報に含まれていません。')
                hand_list = game_info.pop('hand')
            else:
                hand_list = detect_tiles(request.files['image'].read())
                game_info.pop('hand', None)
            if not isinstance(hand_list, list) or any(
                not isinstance(t, str) or t not in VALID_TILES for t in hand_list
            ):
                raise ValueError('手牌は正しい牌表記のリストで指定してください。')
        except (BadRequest, ValueError, NoTilesDetectedError) as exc:
            return jsonify(status='error', message=str(exc)), 400

        score_data = MahjongScorer(
            hand=hand_list, called_mentsu=called_mentsu, **game_info
        ).calculate()
        hand = sorted(hand_list, key=Tile.sort_key)
        if 'error' in score_data:
            return jsonify(status='error', message=score_data['error'], hand=hand), 400

        return jsonify(status='success', data={
            'hand': hand,
            'yaku': list(score_data['yaku']),
            'han': score_data['han'],
            'fu': score_data['fu'],
            'score_name': score_data['score_name'],
            'called_mentsu': [m.tiles for m in called_mentsu],
            **score_data['score'],
        }), 200
    except Exception:
        current_app.logger.exception('点数計算に失敗しました。')
        return jsonify(status='error', message='サーバー内部でエラーが発生しました。'), 500
