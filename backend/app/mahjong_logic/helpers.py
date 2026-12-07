# 牌の定義
# 萬子: 1m-9m, 筒子: 1p-9p, 索子: 1s-9s, 字牌: 1z-7z (東南西北白發中)
# 赤ドラ: 5mr, 5pr, 5sr
TILES = {
    'm': [f'{i}m' for i in range(1, 10)],  # 萬子.
    'p': [f'{i}p' for i in range(1, 10)],  # 筒子.
    's': [f'{i}s' for i in range(1, 10)],  # 索子.
    'z': [f'{i}z' for i in range(1, 8)],   # 字牌 (1z-7z).
}
ALL_TILES = sum(TILES.values(), [])
VALID_TILES = set(ALL_TILES) | {'5mr', '5pr', '5sr'}
YAOCHUHAI = {"1m", "9m", "1p", "9p", "1s", "9s", "1z", "2z", "3z", "4z", "5z", "6z", "7z"}
SANGENPAI = {"5z", "6z", "7z"}

class Tile:
    """牌の情報を扱うヘルパークラス"""
    @staticmethod
    def sort_key(tile: str) -> int:
        """
        牌をソートするためのキーを返す関数.
        
        Args:
            tile (str): 牌の文字列 (例: "1m", "5pr", "7z")
        
        Returns:
            int: ソート用の整数値.
        """
        _tile = tile.replace('r', '')
        suit = 'mpsz'.index(_tile[-1])
        num = int(_tile[:-1])
        return suit * 10 + num
    
    @staticmethod
    def to_normal(tile: str) -> str:
        """
        牌を通常の形式に変換する関数.
        
        Args:
            tile (str): 牌の文字列 (例: "5mr", "1p")

        Returns:
            str: 通常の形式の牌 (例: "5m", "1p")
        """
        return tile.replace('r', '')
    
    @staticmethod
    def is_yaochu(tile: str) -> bool:
        """
        牌が幺九牌（ヤオチュウハイ）かどうかを判定する関数.
        幺九牌は、1m, 9m, 1p, 9p, 1s, 9s, 1z, 2z, 3z, 4z, 5z, 6z, 7z のいずれかです.
        
        Args:
            tile (str): 牌の文字列 (例: "1m", "9p", "5z")
        
        Returns:
            bool: 牌が幺九牌ならTrue、そうでなければFalse.
        """
        return Tile.to_normal(tile) in YAOCHUHAI
    
    @staticmethod
    def is_jihai(tile: str) -> bool:
        """
        牌が字牌（じはい）かどうかを判定する関数.
        
        Args:
            tile (str): 牌の文字列 (例: "1z", "5z", "7z")
        
        Returns:
            bool: 牌が字牌ならTrue、そうでなければFalse.
        """
        return tile[-1] == 'z'
    
    @staticmethod
    def next_tile(tile: str) -> str:
        """
        ドラ表示牌からドラを計算するための関数.
        
        Args:
            tile (str): ドラ表示牌の文字列 (例: "5m", "5pr", "5sr")
            
        Returns:
            str: ドラ牌の文字列 (例: "6m", "6pr", "6sr")
        """
        tile = Tile.to_normal(tile)
        if not tile in ALL_TILES:
            return None
        # 牌の種類と数字を分解
        suit = tile[-1]       # 最後の文字が牌の種類 (m, p, s, z)
        num = int(tile[:-1])  # 数字部分を整数に変換
        
        # 萬子、筒子、索子の処理.
        if suit in 'mps':
            return f"{num % 9 + 1}{suit}"
        # 字牌の処理.
        if suit == 'z':
            if 1 <= num <= 3: return f"{num + 1}z"
            if num == 4: return "1z"
            if 5 <= num <= 6: return f"{num + 1}z"
            if num == 7: return "5z"
        return None


class Call:
    """鳴き（面子）の情報を扱うクラス"""
    def __init__(self, call_type: str, tiles: list[str]):
        """
        鳴き（面子）の初期化.
        
        Args:
            call_type (str)  : 鳴きの種類 ("pon", "chi", "minkan", "kakan")
            tiles (list[str]): 鳴きに含まれる牌のリスト (例: ["1m", "2m", "3m"])
        """
        if call_type == "ankan":
            raise ValueError("Ankan (concealed kong) is not a call.")
        if not isinstance(call_type, str) or call_type not in {"pon", "chi", "minkan", "kakan"}:
            raise ValueError("鳴きの種類が正しくありません。")
        if not isinstance(tiles, list) or any(
            not isinstance(t, str) or t not in VALID_TILES for t in tiles
        ):
            raise ValueError("鳴き牌の表記が正しくありません。")
        normal = sorted([Tile.to_normal(t) for t in tiles], key=Tile.sort_key)
        if call_type == "chi":
            valid = (len(normal) == 3 and normal[0][-1] in 'mps'
                     and len({t[-1] for t in normal}) == 1
                     and [int(t[0]) for t in normal]
                     == list(range(int(normal[0][0]), int(normal[0][0]) + 3)))
        else:
            valid = (len(normal) == (3 if call_type == "pon" else 4)
                     and len(set(normal)) == 1)
        if not valid:
            raise ValueError("鳴きの種類と牌の組み合わせが一致しません。")
        self.call_type = call_type  # "pon", "chi", "minkan", "kakan"
        self.tiles = sorted(tiles, key=Tile.sort_key)
        self.is_open = call_type != "ankan"
    
    def is_kotsu(self) -> bool:
        """
        鳴きが刻子（コーツ）かどうかを判定する関数.
        
        Returns:
            bool: 鳴きが刻子ならTrue、そうでなければFalse.
        """
        return self.call_type in ["pon", "minkan", "ankan", "kakan"]
    
    def is_shuntsu(self) -> bool:
        """
        鳴きが順子（シュンツ）かどうかを判定する関数.
        
        Returns:
            bool: 鳴きが順子ならTrue、そうでなければFalse.
        """
        return self.call_type == "chi"
    
    def is_minkan(self) -> bool:
        """
        鳴きが明槓（ミンカン）かどうかを判定する関数.
        
        Returns:
            bool: 鳴きが明槓ならTrue、そうでなければFalse.
        """
        return self.call_type == "minkan"
    
    def is_kakan(self) -> bool:
        """
        鳴きが加槓（カカン）かどうかを判定する関数.
        
        Returns:
            bool: 鳴きが加槓ならTrue、そうでなければFalse.
        """
        return self.call_type == "kakan"
