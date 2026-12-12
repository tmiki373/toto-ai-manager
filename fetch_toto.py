import json
import math
import os
import re
import hashlib
import datetime
import unicodedata
import gzip
import urllib.request
from bs4 import BeautifulSoup

DATA_FILE = "data.json"
HTML_FILE = "index.html"
DEFAULT_HOME_ADV = 1.11  # v7.2 速報パーサー修正（J1/J2/J3誤読・アディショナルタイム45+3分誤読・販売終了誤認を解消）

STADIUM_COORDS = {
    "札幌": (43.015, 141.410), "八戸": (40.535, 141.464), "仙台": (38.319, 140.881),
    "秋田": (39.725, 140.095), "山形": (38.336, 140.378), "いわき": (37.001, 140.854),
    "鹿島": (35.992, 140.640), "水戸": (36.345, 140.412), "栃木C": (36.326, 139.678),
    "浦和": (35.903, 139.717), "大宮": (35.916, 139.633), "千葉": (35.577, 140.123),
    "柏": (35.848, 139.975), "FC東京": (35.664, 139.527), "東京V": (35.664, 139.527),
    "町田": (35.592, 139.439), "川崎F": (35.585, 139.652), "横浜FM": (35.510, 139.606),
    "横浜FC": (35.469, 139.603), "湘南": (35.343, 139.341), "甲府": (35.622, 138.589),
    "新潟": (37.882, 139.059), "富山": (36.647, 137.194), "清水": (34.984, 138.481),
    "磐田": (34.725, 137.878), "藤枝": (34.869, 138.237), "名古屋": (35.084, 137.170),
    "京都": (35.016, 135.586), "G大阪": (34.802, 135.538), "C大阪": (34.614, 135.518),
    "神戸": (34.656, 135.169), "岡山": (34.680, 133.918), "広島": (34.402, 132.454),
    "徳島": (34.168, 134.617), "今治": (34.041, 132.969), "福岡": (33.585, 130.460),
    "鳥栖": (33.371, 130.520), "長崎": (32.755, 129.865), "大分": (33.200, 131.657),
    "宮崎": (32.029, 131.464), "栃木SC": (36.473, 139.858), "群馬": (36.413, 139.052),
    "松本": (36.179, 137.917), "長野": (36.580, 138.169), "金沢": (36.609, 136.634),
    "沼津": (35.148, 138.868), "岐阜": (35.442, 136.766), "鳥取": (35.457, 134.221),
    "山口": (34.156, 131.442), "讃岐": (34.287, 133.784), "愛媛": (33.767, 132.797),
    "高知": (33.541, 133.504), "北九州": (33.890, 130.888), "熊本": (32.837, 130.800),
    "鹿児島": (31.564, 130.561), "琉球": (26.306, 127.781)
}

TEAM_ALIAS_MAP = {
    "北海道コンサドーレ札幌": "札幌", "コンサドーレ札幌": "札幌", "ヴァンラーレ八戸": "八戸",
    "ベガルタ仙台": "仙台", "ブラウブリッツ秋田": "秋田", "モンテディオ山形": "山形",
    "いわきFC": "いわき", "鹿島アントラーズ": "鹿島", "水戸ホーリーホック": "水戸",
    "栃木シティ": "栃木C", "浦和レッズ": "浦和", "浦和レッドダイヤモンズ": "浦和",
    "RB大宮アルディージャ": "大宮", "大宮アルディージャ": "大宮", "ジェフユナイテッド千葉": "千葉",
    "ジェフユナイテッド市原・千葉": "千葉", "柏レイソル": "柏", "FC東京": "FC東京",
    "東京ヴェルディ": "東京V", "FC町田ゼルビア": "町田", "川崎フロンターレ": "川崎F",
    "川崎": "川崎F", "横浜F・マリノス": "横浜FM", "横浜Fマリノス": "横浜FM",
    "横浜FC": "横浜FC", "湘南ベルマーレ": "湘南", "ヴァンフォーレ甲府": "甲府",
    "アルビレックス新潟": "新潟", "カターレ富山": "富山", "清水エスパルス": "清水",
    "ジュビロ磐田": "磐田", "藤枝MYFC": "藤枝", "名古屋グランパス": "名古屋",
    "京都サンガF.C.": "京都", "京都サンガFC": "京都", "ガンバ大阪": "G大阪",
    "セレッソ大阪": "C大阪", "ヴィッセル神戸": "神戸", "ファジアーノ岡山": "岡山",
    "サンフレッチェ広島": "広島", "徳島ヴォルティス": "徳島", "FC今治": "今治",
    "アビスパ福岡": "福岡", "サガン鳥栖": "鳥栖", "V・ファーレン長崎": "長崎",
    "Vファーレン長崎": "長崎", "大分トリニータ": "大分", "テゲバジャーロ宮崎": "宮崎",
    "栃木SC": "栃木SC", "ザスパ群馬": "群馬", "ザスパクサツ群馬": "群馬",
    "松本山雅FC": "松本", "AC長野パルセイロ": "長野", "ツエーゲン金沢": "金沢",
    "アスルクラロ沼津": "沼津", "FC岐阜": "岐阜", "ガイナーレ鳥取": "鳥取",
    "レノファ山口FC": "山口", "カマタマーレ讃岐": "讃岐", "愛媛FC": "愛媛",
    "高知ユナイテッドSC": "高知", "ギラヴァンツ北九州": "北九州", "ロアッソ熊本": "熊本",
    "鹿児島ユナイテッドFC": "鹿児島", "FC琉球": "琉球"
}

# ESPN速報API照合用（日本語表記/略称 → 英語トークン群）
TEAM_EN_TOKENS = {
    # J1
    "鹿島": ["kashima", "antlers"], "浦和": ["urawa", "reds"], "柏": ["kashiwa", "reysol"],
    "FC東京": ["fc tokyo", "tokyo"], "東京V": ["tokyo verdy", "verdy"], "町田": ["machida", "zelvia"],
    "川崎F": ["kawasaki", "frontale"], "横浜FM": ["yokohama f", "marinos"], "横浜FC": ["yokohama fc"],
    "湘南": ["shonan", "bellmare"], "新潟": ["albirex", "niigata"], "清水": ["shimizu", "s-pulse"],
    "名古屋": ["nagoya", "grampus"], "京都": ["kyoto", "sanga"], "G大阪": ["gamba osaka", "gamba"],
    "C大阪": ["cerezo osaka", "cerezo"], "神戸": ["vissel", "kobe"], "岡山": ["fagiano", "okayama"],
    "広島": ["sanfrecce", "hiroshima"], "福岡": ["avispa", "fukuoka"], "札幌": ["consadole", "sapporo"],
    "鳥栖": ["sagan", "tosu"], "磐田": ["jubilo", "iwata"], "千葉": ["jef", "chiba"],
    "水戸": ["mito", "hollyhock"], "長崎": ["v-varen", "nagasaki"], "仙台": ["vegalta", "sendai"],
    "いわき": ["iwaki"], "徳島": ["tokushima", "vortis"], "山形": ["montedio", "yamagata"],
    "八戸": ["vanraure", "hachinohe"], "大宮": ["omiya", "ardija"], "今治": ["imabari"],
    "甲府": ["ventforet", "kofu"], "富山": ["kataller", "toyama"], "藤枝": ["fujieda"],
    "大分": ["oita", "trinita"], "宮崎": ["tegevajaro", "miyazaki"], "秋田": ["blaublitz", "akita"],
    "栃木C": ["tochigi city"], "栃木SC": ["tochigi sc"], "山口": ["renofa", "yamaguchi"],
    "愛媛": ["ehime"], "熊本": ["roasso", "kumamoto"], "鹿児島": ["kagoshima"], "琉球": ["ryukyu"],
    # プレミアリーグ
    "アーセナル": ["arsenal"], "リヴァプール": ["liverpool"], "リバプール": ["liverpool"],
    "マンチェスターC": ["manchester city", "man city"], "マンC": ["manchester city", "man city"],
    "マンチェスターU": ["manchester united", "man utd"], "マンU": ["manchester united", "man utd"],
    "チェルシー": ["chelsea"], "トッテナム": ["tottenham", "spurs"], "アストン": ["aston villa"],
    "ニューカッスル": ["newcastle"], "ブライトン": ["brighton"], "ウェストハム": ["west ham"],
    "クリスタルパレス": ["crystal palace"], "ブレントフォード": ["brentford"], "フラム": ["fulham"],
    "フルアム": ["fulham"], "ボーンマス": ["bournemouth"], "エヴァートン": ["everton"],
    "エバートン": ["everton"], "ノッティンガム": ["nottingham"], "ウルヴァーハンプトン": ["wolverhampton", "wolves"],
    "ウルブス": ["wolverhampton", "wolves"], "レスター": ["leicester"], "イプスウィッチ": ["ipswich"],
    "サウサンプトン": ["southampton"], "リーズ": ["leeds"], "バーンリー": ["burnley"], "サンダーランド": ["sunderland"],
    # ブンデスリーガ
    "バイエルン": ["bayern"], "ドルトムント": ["dortmund"], "レヴァークーゼン": ["leverkusen"],
    "レバークーゼン": ["leverkusen"], "ライプツィヒ": ["leipzig"], "シュツットガルト": ["stuttgart"],
    "シュトゥットガルト": ["stuttgart"], "フランクフルト": ["frankfurt"], "フライブルク": ["freiburg"],
    "ヴォルフスブルク": ["wolfsburg"], "ボルフスブルク": ["wolfsburg"], "ブレーメン": ["werder", "bremen"],
    "メンヘングラートバッハ": ["gladbach", "monchengladbach"], "ボルシアMG": ["gladbach", "monchengladbach"],
    "ウニオン": ["union berlin"], "マインツ": ["mainz"], "アウクスブルク": ["augsburg"],
    "ホッフェンハイム": ["hoffenheim"], "ハイデンハイム": ["heidenheim"], "ボーフム": ["bochum"],
    "ザンクトパウリ": ["st. pauli", "st pauli"], "キール": ["kiel"], "ハンブルガー": ["hamburg"], "ケルン": ["koln", "cologne"],
    # ラ・リーガ / セリエA / リーグアン / CL・EL常連
    "レアルマドリード": ["real madrid"], "バルセロナ": ["barcelona"], "アトレティコ": ["atletico madrid", "atletico"],
    "Aマドリー": ["atletico madrid", "atletico"], "ビルバオ": ["athletic club", "athletic bilbao"],
    "ソシエダ": ["real sociedad"], "ビジャレアル": ["villarreal"], "ベティス": ["real betis", "betis"],
    "セビージャ": ["sevilla"], "バレンシア": ["valencia"], "ジローナ": ["girona"], "セルタ": ["celta"],
    "インテル": ["inter milan", "internazionale", "inter"], "ミラン": ["ac milan", "milan"],
    "ユヴェントス": ["juventus"], "ユベントス": ["juventus"], "ナポリ": ["napoli"],
    "アタランタ": ["atalanta"], "ローマ": ["as roma", "roma"], "ラツィオ": ["lazio"],
    "フィオレンティーナ": ["fiorentina"], "ボローニャ": ["bologna"], "トリノ": ["torino"],
    "パリ": ["paris saint", "psg"], "モナコ": ["monaco"], "マルセイユ": ["marseille"],
    "リール": ["lille"], "リヨン": ["lyon"], "ニース": ["nice"], "ランス": ["lens"], "ブレスト": ["brest"],
    "PSV": ["psv", "eindhoven"], "アイントホーフェン": ["psv", "eindhoven"],
    "フェイエノールト": ["feyenoord"], "アヤックス": ["ajax"], "AZ": ["az alkmaar"],
    "ポルト": ["porto"], "ベンフィカ": ["benfica"], "スポルティング": ["sporting cp", "sporting"],
    "セルティック": ["celtic"], "レンジャーズ": ["rangers"], "クラブブルッヘ": ["club brugge", "brugge"],
    "ブルッヘ": ["club brugge", "brugge"], "スラヴィア": ["slavia prague", "slavia"],
    "スラビア": ["slavia prague", "slavia"], "スパルタプラハ": ["sparta prague"],
    "シャフタール": ["shakhtar"], "ザルツブルク": ["salzburg"], "シュトゥルム": ["sturm graz"],
    "ガラタサライ": ["galatasaray"], "フェネルバフチェ": ["fenerbahce"], "オリンピアコス": ["olympiacos"],
    "ディナモザグレブ": ["dinamo zagreb"], "ツルヴェナ": ["crvena zvezda", "red star"],
    "ヤングボーイズ": ["young boys"], "ボデ": ["bodo/glimt", "bodo"], "コペンハーゲン": ["copenhagen"],
}

ESPN_OVERSEAS_LEAGUES = [
    "uefa.champions", "uefa.europa", "uefa.europa.conf",
    "eng.1", "ger.1", "esp.1", "ita.1", "fra.1", "ned.1", "por.1"
]

INVALID_TEAM_EXACT = {
    "開催日", "試合日", "競技場", "スタジアム", "指定試合", "ホーム", "アウェイ",
    "対戦カード", "投票率", "販売終了", "締切", "結果", "くじ", "払戻", "合計",
    "未発表", "中止", "延期", "一覧", "スケジュール", "購入", "ネット決済", "データ",
    "vs", "VS", "Vs", "対", "試合", "No", "NO", "枠", "チーム", "対戦"
}

STADIUM_ONLY_HINTS = (
    "スタジアム", "競技場", "ドーム", "アリーナ", "パーク", "グラウンド", "球技場",
    "埼玉", "日産ス", "味スタ", "豊田ス", "ノエスタ", "パナスタ", "ヨドコウ", "デンカ",
    "エディオン", "Eピース", "ベススタ", "ニッパツ", "レモンS", "三協F柏", "カシマ",
    "サンガS", "ユアスタ", "プレド", "ヤマハ", "アイスタ", "JFEス", "フクアリ", "NACK",
    "Gスタ", "U等々力", "等々力", "ピースタ", "駅スタ", "クラド", "ソユスタ", "NDスタ"
)

VERIFIED_ROUND_RESULTS = {
    "1672": {
        "1": {"hs": 1, "as": 1, "res": "0", "status": "final"}, "2": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "3": {"hs": 3, "as": 2, "res": "1", "status": "final"}, "4": {"hs": 5, "as": 4, "res": "1", "status": "final"},
        "5": {"hs": 1, "as": 3, "res": "2", "status": "final"}, "6": {"hs": 1, "as": 6, "res": "2", "status": "final"},
        "7": {"hs": 1, "as": 2, "res": "2", "status": "final"}, "8": {"hs": 4, "as": 0, "res": "1", "status": "final"},
        "9": {"hs": 0, "as": 2, "res": "2", "status": "final"}, "10": {"hs": 2, "as": 3, "res": "2", "status": "final"},
        "11": {"hs": 2, "as": 2, "res": "0", "status": "final"}, "12": {"hs": 1, "as": 0, "res": "1", "status": "final"},
        "13": {"hs": 2, "as": 1, "res": "1", "status": "final"}
    },
    "1676": {
        "1": {"hs": 3, "as": 2, "res": "1", "status": "final"}, "2": {"hs": 0, "as": 0, "res": "0", "status": "final"},
        "3": {"hs": 1, "as": 0, "res": "1", "status": "final"}, "4": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "5": {"hs": 2, "as": 2, "res": "0", "status": "final"}, "6": {"hs": 0, "as": 1, "res": "2", "status": "final"},
        "7": {"hs": 0, "as": 0, "res": "0", "status": "final"}, "8": {"hs": 1, "as": 0, "res": "1", "status": "final"},
        "9": {"hs": 1, "as": 1, "res": "0", "status": "final"}, "10": {"hs": 0, "as": 1, "res": "2", "status": "final"},
        "11": {"hs": 1, "as": 0, "res": "1", "status": "final"}, "12": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "13": {"hs": 3, "as": 1, "res": "1", "status": "final"}
    },
    "1677": {
        "1": {"hs": 1, "as": 1, "res": "0", "status": "final"}, "2": {"hs": 3, "as": 2, "res": "1", "status": "final"},
        "3": {"hs": 1, "as": 2, "res": "2", "status": "final"}, "4": {"hs": 2, "as": 0, "res": "1", "status": "final"},
        "5": {"hs": 3, "as": 0, "res": "1", "status": "final"}
    },
    "1678": {
        "1": {"hs": 3, "as": 5, "res": "2", "status": "final"}, "2": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "3": {"hs": 1, "as": 2, "res": "2", "status": "final"}, "4": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "5": {"hs": 0, "as": 1, "res": "2", "status": "final"}, "6": {"hs": 3, "as": 2, "res": "1", "status": "final"},
        "7": {"hs": 2, "as": 1, "res": "1", "status": "final"}, "8": {"hs": 2, "as": 4, "res": "2", "status": "final"},
        "9": {"hs": 2, "as": 1, "res": "1", "status": "final"}, "10": {"hs": 1, "as": 1, "res": "0", "status": "final"},
        "11": {"hs": 0, "as": 0, "res": "0", "status": "final"}, "12": {"hs": 0, "as": 0, "res": "0", "status": "final"},
        "13": {"hs": 2, "as": 1, "res": "1", "status": "final"}
    }
}


def load_existing_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    if not isinstance(d.get("rounds"), dict):
                        d["rounds"] = {}
                    if not isinstance(d.get("model_params"), dict):
                        d["model_params"] = {"home_adv": DEFAULT_HOME_ADV}
                    return d
        except Exception:
            pass
    return {"rounds": {}, "model_params": {"home_adv": DEFAULT_HOME_ADV}}


def fetch_url(url, timeout=12):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
        "Accept-Language": "ja,en-US;q=0.9,en;q=0.8"
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read()
            if raw[:2] == b"\x1f\x8b":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass

            def _norm_enc(e):
                el = (e or "").strip().lower()
                if el in ("shift_jis", "shift-jis", "sjis", "x-sjis", "ms932", "windows-31j"):
                    return "cp932"
                return el

            enc_candidates = []
            try:
                ct = res.headers.get("Content-Type", "")
                m_ct = re.search(r"charset=([\w\-]+)", ct, re.IGNORECASE)
                if m_ct:
                    ne = _norm_enc(m_ct.group(1))
                    if ne and ne not in enc_candidates:
                        enc_candidates.append(ne)
            except Exception:
                pass
            m_meta = re.search(br"charset=[\x22'\s]*([a-zA-Z0-9_\-]+)", raw[:2048], re.IGNORECASE)
            if m_meta:
                try:
                    ne = _norm_enc(m_meta.group(1).decode("ascii"))
                    if ne and ne not in enc_candidates:
                        enc_candidates.append(ne)
                except Exception:
                    pass
            for base_enc in ["utf-8", "cp932", "shift_jis", "euc-jp"]:
                if base_enc not in enc_candidates:
                    enc_candidates.append(base_enc)
            for enc in enc_candidates:
                try:
                    txt = raw.decode(enc)
                    if len(txt.strip()) > 20:
                        return txt
                except Exception:
                    continue
    except Exception as e:
        print("[Fetch failed]", url, e)
    return ""


def cell_text_with_img_alt(cell):
    """セル内テキストを取得。テキストが空でも <img alt='VS'> 等のalt属性を拾う（toto公式テーブル対応）"""
    txt = unicodedata.normalize("NFKC", cell.get_text(" ", strip=True))
    if txt:
        return txt
    alts = []
    for img in cell.find_all("img"):
        alt = ""
        try:
            alt = img.get("alt") or ""
        except Exception:
            pass
        alt_n = unicodedata.normalize("NFKC", alt).strip()
        if alt_n:
            alts.append(alt_n)
    return " ".join(alts)


def infer_date_near(mon, day, ref_date):
    """基準日(ref_date)から±6か月の範囲で最も近い年を自動補完する（年跨ぎ完全対応）"""
    diff = mon - ref_date.month
    yr = ref_date.year
    if diff > 6:
        yr -= 1
    elif diff < -6:
        yr += 1
    return datetime.date(yr, mon, day)


def norm_team(name):
    nfkc = unicodedata.normalize("NFKC", name or "")
    nfkc = re.sub(r"[\(（\[【][^\)）\]】]{0,14}[\)）\]】]", "", nfkc)
    clean = re.sub(r"\s+", "", nfkc).strip("・-－ー:/|")
    for k in sorted(TEAM_ALIAS_MAP.keys(), key=len, reverse=True):
        v = TEAM_ALIAS_MAP[k]
        if v == clean or k == clean or (len(k) >= 3 and k in clean):
            return v
    return clean


def canonical_team_key(name):
    return re.sub(r"[・\.\-\s]", "", norm_team(name)).lower()


def is_known_jleague_team(name, stats=None):
    return bool(name and (name in STADIUM_COORDS or name in TEAM_ALIAS_MAP.values() or (stats and name in stats)))


def is_overseas_round_games(official_games, stats=None):
    if not official_games:
        return False
    known = sum(1 for g in official_games if is_known_jleague_team(g[4], stats) and is_known_jleague_team(g[5], stats))
    return known < len(official_games) / 2.0


def is_stadium_cell(txt):
    t = unicodedata.normalize("NFKC", txt or "").strip()
    if not t:
        return False
    if is_known_jleague_team(norm_team(t)) and not any(t.endswith(s) for s in ("ス", "ド", "S", "スタ", "ドーム", "スタジアム", "競技場", "球技場")):
        return False
    return any(h in t for h in STADIUM_ONLY_HINTS)


def is_valid_team_name(name):
    if not name:
        return False
    if name in STADIUM_COORDS or name in TEAM_ALIAS_MAP.values():
        return True
    if len(name) < 2 or len(name) > 28:
        return False
    if re.fullmatch(r"[\d\W_]+", name) or re.search(r"\d{1,2}[:/月]\d{1,2}|[%％]|円", name):
        return False
    if name in INVALID_TEAM_EXACT:
        return False
    if any(kw in name for kw in ("販売終了", "指定試合", "対戦カード", "投票率", "ネット決済", "スケジュール", "開催日", "競技場")):
        return False
    return True


def extract_two_teams_in_order(text, stats=None):
    nfkc = unicodedata.normalize("NFKC", text or "")
    patterns = list(TEAM_ALIAS_MAP.items()) + [(v, v) for v in STADIUM_COORDS.keys()]
    if stats:
        patterns += [(v, v) for v in stats.keys()]
    patterns.sort(key=lambda x: len(x[0]), reverse=True)
    masked, found = nfkc, []
    for pat, canonical in patterns:
        idx = masked.find(pat)
        if idx != -1:
            found.append((idx, canonical))
            masked = masked[:idx] + ("_" * len(pat)) + masked[idx + len(pat):]
    found.sort(key=lambda x: x[0])
    ordered = []
    for _, tm in found:
        if tm not in ordered:
            ordered.append(tm)
    return ordered[:2]


def extract_two_teams_from_tr(tr, stats=None):
    """
    HTML表の<tr>セル構造からホーム・アウェイを厳密抽出する。
    <img alt="VS">・ハイフン区切り・スコア区切り・競技場列除外・海外クラブ名すべてに対応。
    """
    cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
    # 1) 独立した VS / vs / 対 / - / － セルの左右（toto公式・楽天スケジュール表の標準構造）
    for i, c in enumerate(cells):
        cs = c.strip()
        if re.fullmatch(r"(?:vs|VS|Vs|V\.S\.|対|[-－ー])", cs) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a and not is_stadium_cell(cells[i - 1]):
                return [h, a]
    # 2) 1セル内に "チームA vs チームB"
    for c in cells:
        parts = re.split(r"\s*(?:vs|VS|Vs|V\.S\.|対)\s*", c.strip())
        if len(parts) == 2:
            h, a = norm_team(parts[0]), norm_team(parts[1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    # 3) スコアセル ("2-1", "10-0", "1-1 (PK4-3)") または楽天投票画面 ("引き分け") の左右（ゼロ埋め日付除外）
    for i, c in enumerate(cells):
        cs = c.strip()
        is_date_cell = bool(re.fullmatch(r"(?:0\d|1[0-2])-(?:0\d|[12]\d|3[01])", cs))
        is_score_cell = (not is_date_cell) and bool(re.match(r"^([0-9]|1[0-5])\s*[-－ー]\s*([0-9]|1[0-5])(?:\s*[\(（].*[\)）])?$", cs))
        if (is_score_cell or "引き分け" in cs) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    # 4) 枠番号・日付・時刻・競技場・投票率を除いた隣接チーム候補2セル（区切りセルが空画像でalt無しの時用）
    team_cands = []
    for c in cells:
        cs = c.strip()
        if not cs or re.fullmatch(r"(?:第)?0?([1-9]|1[0-4])(?:枠|\.)?", cs):
            continue
        if re.search(r"^\d{1,2}[/月\-]\d{1,2}|^\d{1,2}:\d{2}|[%％]$|^(?:試合終了|前半|後半|中止|延期)$", cs):
            continue
        if is_stadium_cell(cs):
            continue
        nt = norm_team(cs)
        if is_valid_team_name(nt):
            team_cands.append(nt)
    if len(team_cands) == 2 and team_cands[0] != team_cands[1]:
        return team_cands
    # 5) 最終フォールバック：競技場セルを除いてJリーグ既知クラブを左から2つ抽出
    non_stad = [c for c in cells if not is_stadium_cell(c)]
    return extract_two_teams_in_order(" ".join(non_stad), stats)


def validate_games(games, expected_counts=(13, 5)):
    """ガード①: 枠番号の完全連続性・チーム名妥当性・同一回内のチーム重複ゼロを検証"""
    if not games:
        return False
    frames = [g[0] for g in games]
    if len(frames) not in expected_counts or frames != list(range(1, len(frames) + 1)):
        return False
    seen = set()
    for g in games:
        hn, an = g[4], g[5]
        if not is_valid_team_name(hn) or not is_valid_team_name(an) or hn == an:
            return False
        hk, ak = canonical_team_key(hn), canonical_team_key(an)
        if hk in seen or ak in seen:
            return False
        seen.update([hk, ak])
    return True


def parse_direct_table_rows(tbl, stats, today, max_frame=13):
    """
    対象<table>直下の<tr>を解析する。
    - BIG(14試合)テーブルを即除外
    - rowspan結合された開催日を直前行から正確に引き継ぐ（2試合目以降がtodayになるバグ解消）
    - <img alt="VS"> や 5〜6列レイアウトに対応
    """
    wds = ["月", "火", "水", "木", "金", "土", "日"]
    frame_map = {}
    last_match_d = None
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    for tr in direct_trs:
        cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
        row_txt = " ".join(c for c in cells if c)
        if len(row_txt) < 6 or len(row_txt) > 360:
            continue

        # 行内に日付があれば更新（rowspanで行をまたぐ次行へ引き継ぐ）
        m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", row_txt)
        if m_md:
            try:
                last_match_d = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), today)
            except Exception:
                pass

        f_idx = None
        for c in cells[:6]:
            cs = c.strip()
            m = re.fullmatch(r"(?:第)?0?([1-9]|1[0-4])(?:枠|\.)?", cs)
            if m:
                v = int(m.group(1))
                if v == 14:
                    return []
                if 1 <= v <= max_frame:
                    f_idx = v
                    break
        if f_idx is None or f_idx in frame_map:
            continue

        teams = extract_two_teams_from_tr(tr, stats)
        if len(teams) != 2:
            continue

        match_d = last_match_d or today
        m_ko = re.search(r"\b((?:[01]?\d|2[0-3]):[0-5]\d)\b", row_txt)
        ko_str = m_ko.group(1).zfill(5) if m_ko else ""
        d_str = "{}月{}日({}) {}".format(match_d.month, match_d.day, wds[match_d.weekday()], ko_str or "時刻未定")
        frame_map[f_idx] = (f_idx, match_d, match_d.strftime("%Y-%m-%d"), d_str, teams[0], teams[1], ko_str)
    return [frame_map[k] for k in sorted(frame_map.keys())]


def extract_deadline_from_text(text):
    nfkc = unicodedata.normalize("NFKC", text or "")
    date_pat = r"(\d{4})[年/](\d{1,2})[月/](\d{1,2})日?(?:\(([月火水木金土日])\))?"
    for pat in [
        r"販売終了日?[^\d]{0,12}" + date_pat + r"[^\d]{0,30}ネット決済\)?\s*(\d{1,2}:\d{2})",
        r"(?:販売終了|販売締切|ネット決済)[^\d]{0,18}" + date_pat + r"\s*(\d{1,2}:\d{2})"
    ]:
        m = re.search(pat, nfkc)
        if m:
            y, mo, d, wd, hm = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
            if not wd:
                try:
                    wd = ["月", "火", "水", "木", "金", "土", "日"][datetime.date(y, mo, d).weekday()]
                except Exception:
                    wd = ""
            wd_str = "({})".format(wd) if wd else ""
            return "{}年{:02d}月{:02d}日{} {}締切".format(y, mo, d, wd_str, hm.zfill(5))
    return ""


def parse_deadline_dt(deadline_str):
    """締切文字列をJSTのdatetimeへ変換（デフォルト表示回の自動選定用）"""
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日[^\d]{0,8}(\d{1,2}):(\d{2})", deadline_str or "")
    if not m:
        return None
    try:
        return datetime.datetime(
            int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)),
            tzinfo=datetime.timezone(datetime.timedelta(hours=9))
        )
    except Exception:
        return None


def classify_lot_heading(txt, strict_re, loose_re, allow_loose=True):
    """見出しテキストから (rid, lot_kind) を判定する"""
    m = strict_re.search(txt)
    if not m and allow_loose:
        m = loose_re.search(txt)
    if not m:
        return None, None
    rid = m.group(1)
    raw = re.sub(r"\s+", "", m.group(2)).lower()
    if "goal2" in raw or "big" in raw:
        return rid, "ignore"
    if "goal3" in raw:
        return rid, "goal3"
    if "a組" in raw:
        return rid, "miniA"
    if "b組" in raw:
        return rid, "miniB"
    return rid, "toto"


def detect_table_internal_heading(tbl, strict_re, loose_re):
    """
    <table>自身の<caption>や先頭3行の直下<tr>から回号・くじ種見出しを先行検出する。
    BeautifulSoupが<table>を子<th>/<td>より先に訪問してしまう順序バグを根本解消する。
    """
    cap = tbl.find("caption")
    if cap is not None:
        rid, lot = classify_lot_heading(unicodedata.normalize("NFKC", cap.get_text(" ", strip=True)), strict_re, loose_re, True)
        if rid:
            return rid, lot
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    for tr in direct_trs[:3]:
        txt = unicodedata.normalize("NFKC", tr.get_text(" ", strip=True))
        if txt and len(txt) <= 140:
            rid, lot = classify_lot_heading(txt, strict_re, loose_re, True)
            if rid:
                return rid, lot
    return None, None


def parse_official_lot_info_sections(html, stats, today):
    """
    ガード②（セクション見出し厳格紐づけ・table内見出し先行検出＋table外締切抽出対応）
    """
    sections = {}
    if not html:
        return sections
    soup = BeautifulSoup(html, "html.parser")
    cur_rid, cur_lot = "", ""
    lot_pat = r"(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto\s*GOAL2|MEGA\s*BIG|100円BIG|mini\s*BIG|BIG1000|BIG|toto)"
    lot_strict = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"\s*(?:くじ情報|指定試合|開催情報)")
    lot_loose = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"(?:\s|$|[\(（])")

    for el in soup.find_all(["h1", "h2", "h3", "h4", "caption", "p", "div", "th", "td", "table"]):
        if el.name != "table":
            if el.find("table") is not None:
                continue
            txt = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
            if not txt or len(txt) > 160:
                continue
            allow_loose = (el.find("a") is None)
            rid, lot = classify_lot_heading(txt, lot_strict, lot_loose, allow_loose=allow_loose)
            if rid:
                cur_rid, cur_lot = rid, lot
                if cur_lot != "ignore":
                    sections.setdefault(cur_rid, {"toto": [], "miniA": [], "goal3": [], "deadline": ""})
            elif cur_rid and cur_lot != "ignore" and cur_rid in sections:
                dl = extract_deadline_from_text(txt)
                if dl and (not sections[cur_rid]["deadline"] or cur_lot in ("toto", "miniA")):
                    sections[cur_rid]["deadline"] = dl
        else:
            # table内部に<caption>や先頭見出し行があればtable解析前に状態を更新
            i_rid, i_lot = detect_table_internal_heading(el, lot_strict, lot_loose)
            if i_rid:
                cur_rid, cur_lot = i_rid, i_lot
                if cur_lot != "ignore":
                    sections.setdefault(cur_rid, {"toto": [], "miniA": [], "goal3": [], "deadline": ""})

            if not cur_rid or cur_lot == "ignore" or cur_rid not in sections:
                continue
            direct_trs = [tr for tr in el.find_all("tr") if tr.find_parent("table") == el]
            if not direct_trs:
                continue
            direct_txt = " ".join(unicodedata.normalize("NFKC", tr.get_text(" ", strip=True)) for tr in direct_trs)
            dl = extract_deadline_from_text(direct_txt)
            if dl and (not sections[cur_rid]["deadline"] or cur_lot in ("toto", "miniA")):
                sections[cur_rid]["deadline"] = dl

            if cur_lot == "toto" and not sections[cur_rid]["toto"]:
                g = parse_direct_table_rows(el, stats, today, 13)
                if validate_games(g, (13,)):
                    sections[cur_rid]["toto"] = g
            elif cur_lot == "miniA" and not sections[cur_rid]["miniA"]:
                g = parse_direct_table_rows(el, stats, today, 5)
                if validate_games(g, (5,)):
                    sections[cur_rid]["miniA"] = g
            elif cur_lot == "goal3" and not sections[cur_rid]["goal3"]:
                g = parse_direct_table_rows(el, stats, today, 3)
                if validate_games(g, (3,)):
                    sections[cur_rid]["goal3"] = g
    return sections


def verify_page_round_id(soup, expected_rid):
    """ガード③: ページ全体から要求回号の存在を検証（ヘッダー長2000文字超での誤却下を解消）"""
    if not expected_rid:
        return True
    hdrs = " ".join(unicodedata.normalize("NFKC", t.get_text(" ", strip=True)) for t in soup.find_all(["title", "h1", "h2", "h3", "caption"]))
    found = re.findall(r"第\s*(\d{4})\s*回", hdrs)
    if found:
        return expected_rid in found
    full_txt = unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))[:25000]
    found_b = re.findall(r"第\s*(\d{4})\s*回", full_txt)
    return expected_rid in found_b


def parse_rakuten_schedule_page(html, expected_rid, stats, today):
    """楽天totoスケジュールページから本戦/miniAとGOAL3を抽出（table内見出し先行検出・BIGバナー誤除外防止）"""
    if not html:
        return "", [], []
    soup = BeautifulSoup(html, "html.parser")
    if not verify_page_round_id(soup, expected_rid):
        return "", [], []
    dl = extract_deadline_from_text(soup.get_text(" ", strip=True))
    best_main, best_g3 = [], []
    cur_lot = ""
    lot_hdr_re = re.compile(r"(?:第\s*\d{4}\s*回\s*)?(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto\s*GOAL2|MEGA\s*BIG|100円BIG|mini\s*BIG|BIG1000|BIG|toto)", re.IGNORECASE)

    def _update_lot(txt):
        m_lot = lot_hdr_re.search(txt)
        if not m_lot:
            return None
        compact = re.sub(r"\s+", "", m_lot.group(1)).lower()
        if "goal2" in compact or "big" in compact or "b組" in compact:
            return "ignore"
        if "goal3" in compact:
            return "goal3"
        if "a組" in compact:
            return "miniA"
        return "toto"

    for el in soup.find_all(["h1", "h2", "h3", "h4", "caption", "p", "div", "table"]):
        if el.name != "table":
            if el.find("table") is not None:
                continue
            txt = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
            if not txt or len(txt) > 80:
                continue
            is_heading = el.name in ("h1", "h2", "h3", "h4", "caption") or bool(re.search(r"第\s*\d{4}\s*回", txt))
            if not is_heading or el.find("a") is not None:
                continue
            new_lot = _update_lot(txt)
            if new_lot:
                cur_lot = new_lot
        else:
            cap = el.find("caption")
            if cap is not None:
                nl = _update_lot(unicodedata.normalize("NFKC", cap.get_text(" ", strip=True)))
                if nl:
                    cur_lot = nl
            if cur_lot == "ignore":
                continue
            g = parse_direct_table_rows(el, stats, today, 13)
            if cur_lot == "goal3":
                if validate_games(g, (3,)) and not best_g3:
                    best_g3 = g
            else:
                if validate_games(g, (13, 5)) and len(g) > len(best_main):
                    best_main = g
                elif validate_games(g, (3,)) and not best_g3:
                    best_g3 = g
    return dl, best_main, best_g3


def map_goal3_frames(official_games, goal3_games):
    """GOAL3の指定3試合を本戦/miniA枠番号へ変換（海外略称の前方一致フォールバック対応）"""
    if not official_games or len(goal3_games) != 3:
        return [1, 2, 3]
    p2f = {(canonical_team_key(g[4]), canonical_team_key(g[5])): g[0] for g in official_games}
    frames = []
    for g3 in goal3_games:
        hk, ak = canonical_team_key(g3[4]), canonical_team_key(g3[5])
        f = p2f.get((hk, ak))
        if not f:
            for g in official_games:
                oh, oa = canonical_team_key(g[4]), canonical_team_key(g[5])
                if (hk[:3] and (hk[:3] in oh or oh[:3] in hk)) and (ak[:3] and (ak[:3] in oa or oa[:3] in ak)):
                    f = g[0]
                    break
        if f and f not in frames:
            frames.append(f)
    return frames if len(frames) == 3 else [1, 2, 3]


def is_result_entry_final(entry, match_date_iso="", today=None):
    """結果レコードが確定済（finalまたはcancelled）か判定する。live/htは必ずFalse（再取得対象）"""
    if not isinstance(entry, dict):
        return False
    st = str(entry.get("status") or "").lower()
    if st in ("final", "cancelled"):
        return entry.get("hs") not in ("-", "", None)
    if st in ("live", "ht"):
        return False
    # レガシーデータ（status未付与）はスコア有り＆試合日が2日以上前の場合のみ確定扱い
    if entry.get("hs") in ("-", "", None):
        return False
    if match_date_iso and today:
        try:
            md = datetime.date.fromisoformat(str(match_date_iso)[:10])
            return md <= today - datetime.timedelta(days=2)
        except Exception:
            pass
    return True


def fetch_all_official_rounds(stats, today, existing_rounds=None):
    """発表済みの全開催回を網羅取得＋多重検証"""
    rids = set()
    for rk in (existing_rounds or {}).keys():
        m = re.search(r"第(\d{4})回", rk)
        if m:
            rids.add(int(m.group(1)))

    # 1) 公式「現在販売中くじ情報」から全有効回を一括セクション抽出
    combined = {}
    ov_html = fetch_url("https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form", 12)
    for rid_s, s_val in parse_official_lot_info_sections(ov_html, stats, today).items():
        rids.add(int(rid_s))
        combined[rid_s] = s_val

    # 2) 公式販売スケジュール一覧・楽天totoから発表済み回号を全探索
    for u in [
        "https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001InittotoSerLotSchedule.form",
        "https://toto.rakuten.co.jp/toto/",
        "https://toto.rakuten.co.jp/toto/schedule/",
        "https://toto.rakuten.co.jp/minitoto/",
    ]:
        h = fetch_url(u, 12)
        if h:
            for m in re.findall(r"第\s*(\d{4})\s*回", unicodedata.normalize("NFKC", BeautifulSoup(h, "html.parser").get_text(" ", strip=True))):
                rids.add(int(m))

    if not rids:
        return []
    max_id = max(rids)
    scan_min = max(1600, max_id - 10)
    rids.update(range(scan_min, max_id + 6))

    # 全試合が「確定済(final/cancelled)」の過去回のみ日程再クロールをスキップ（live速報中の回はスキップしない）
    completed_existing_rids = set()
    for rk, rv in (existing_rounds or {}).items():
        if not isinstance(rv, dict) or not rv.get("matches"):
            continue
        m_ex = re.search(r"第(\d{4})回", rk)
        if not m_ex:
            continue
        acts = rv.get("actual_results") if isinstance(rv.get("actual_results"), dict) else {}
        matches_list = rv.get("matches") if isinstance(rv.get("matches"), list) else []
        all_done = bool(matches_list) and all(
            isinstance(m, dict)
            and is_result_entry_final(acts.get(str(m.get("f"))), m.get("match_date", ""), today)
            for m in matches_list
        )
        if all_done and "公式スケジュール準拠" not in rk:
            completed_existing_rids.add(m_ex.group(1))

    results, seen_sigs = [], {}
    for rk, rv in (existing_rounds or {}).items():
        if not isinstance(rv, dict) or not rv.get("matches"):
            continue
        m_ex = re.search(r"第(\d{4})回", rk)
        if m_ex and m_ex.group(1) in completed_existing_rids:
            ex_sig = tuple(
                (int(m.get("f", 0)), canonical_team_key(m.get("h", "")), canonical_team_key(m.get("a", "")))
                for m in sorted(rv["matches"], key=lambda x: int(x.get("f", 0)))
            )
            seen_sigs[ex_sig] = m_ex.group(1)

    for rid in [str(x) for x in sorted(rids) if x >= scan_min]:
        if rid in completed_existing_rids:
            continue
        sec = combined.get(rid)
        if not sec or (not sec.get("toto") and not sec.get("miniA")):
            h_ind = fetch_url("https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form?holdCntId={}".format(rid), 12)
            sec = parse_official_lot_info_sections(h_ind, stats, today).get(rid)

        primary = (sec.get("toto") or sec.get("miniA")) if sec else []
        deadline = (sec.get("deadline") or "公式スケジュール準拠") if sec else "公式スケジュール準拠"
        g3_games = sec.get("goal3", []) if sec else []
        verified = 1 if primary else 0

        rak_urls = ["https://toto.rakuten.co.jp/toto/schedule/{}/".format(rid)]
        if len(primary) != 13:
            rak_urls.append("https://toto.rakuten.co.jp/minitoto/schedule/{}/".format(rid))
        if not primary:
            rak_urls.append("https://toto.rakuten.co.jp/toto/vote/voteTotoChoiceSchedule/{}/".format(rid))
        for ru in rak_urls:
            r_dl, r_games, r_g3 = parse_rakuten_schedule_page(fetch_url(ru, 10), rid, stats, today)
            if r_dl and deadline == "公式スケジュール準拠":
                deadline = r_dl
            if r_g3 and not g3_games:
                g3_games = r_g3
            if r_games:
                if primary and len(r_games) == len(primary):
                    matched = sum(
                        1 for a, b in zip(primary, r_games)
                        if canonical_team_key(a[4])[:3] == canonical_team_key(b[4])[:3]
                        and canonical_team_key(a[5])[:3] == canonical_team_key(b[5])[:3]
                    )
                    if matched >= len(primary) - 1:
                        verified += 1
                        break
                    continue
                elif primary and len(primary) == 5 and len(r_games) == 13:
                    matched5 = sum(
                        1 for a, b in zip(primary, r_games[:5])
                        if canonical_team_key(a[4])[:3] == canonical_team_key(b[4])[:3]
                        and canonical_team_key(a[5])[:3] == canonical_team_key(b[5])[:3]
                    )
                    if matched5 >= 4:
                        primary, verified = r_games, verified + 1
                        break
                    continue
                elif not primary:
                    primary, verified = r_games, 1
                    break

        if not validate_games(primary, (13, 5)):
            continue

        sig = tuple((g[0], canonical_team_key(g[4]), canonical_team_key(g[5])) for g in primary)
        if sig in seen_sigs:
            print("[GUARD REJECT] Duplicate card: 第{}回 == 第{}回".format(rid, seen_sigs[sig]))
            continue
        seen_sigs[sig] = rid

        min_d, max_d = min(g[1] for g in primary), max(g[1] for g in primary)
        if max_d >= today - datetime.timedelta(days=4):
            g3_frames = map_goal3_frames(primary, g3_games)
            results.append((rid, "第{}回".format(rid), deadline, primary, g3_frames, min_d, max_d, verified))
            print("[ROUND OK] 第{}回: {}試合 / 締切={} / GOAL3={} / 検証ソース={}".format(rid, len(primary), deadline, g3_frames, verified))

    return sorted(results, key=lambda x: int(x[0]))


def get_official_vote_rates(rid, is_overseas=False, is_mini_only=False):
    best_votes = {}
    if not rid:
        return best_votes
    target_cnt = 5 if is_mini_only else 13
    cid = "06" if is_mini_only else "01"
    assorts = ["Q", "1"] if is_overseas else ["1", "Q"]
    urls = [
        "https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?holdCntId={}&commodityId={}".format(rid, cid)
    ] + [
        "https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form?holdCntId={}&commodityId={}&gameAssortment={}&fromId=SSIN026".format(rid, cid, a)
        for a in assorts
    ]

    for u in urls:
        html = fetch_url(u, 10)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        if not verify_page_round_id(soup, rid):
            continue
        for tbl in soup.find_all("table"):
            direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
            if not direct_trs:
                continue
            cand_votes = {}
            last_f_idx = None
            for tr in direct_trs:
                cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
                if not cells:
                    continue
                f_idx = None
                for c in cells[:4]:
                    m_f = re.fullmatch(r"(?:第)?0?([1-9]|1[0-3])(?:枠|\.)?", c.strip())
                    if m_f:
                        v = int(m_f.group(1))
                        if 1 <= v <= target_cnt:
                            f_idx = v
                            last_f_idx = f_idx
                            break
                row_txt = " ".join(cells)
                pcts = [float(x) for x in re.findall(r"(\d{1,3}(?:\.\d+)?)\s*[%％]", row_txt)]
                target_f = f_idx or last_f_idx
                if target_f and target_f not in cand_votes and len(pcts) >= 3 and 95.0 <= sum(pcts[:3]) <= 105.0:
                    cand_votes[target_f] = [round(pcts[0], 1), round(pcts[1], 1), round(pcts[2], 1)]
                    last_f_idx = None
            if len(cand_votes) > len(best_votes):
                best_votes = cand_votes
        if len(best_votes) >= target_cnt:
            break
    return best_votes


def calc_travel_penalty(h_team, a_team):
    c1, c2 = STADIUM_COORDS.get(h_team), STADIUM_COORDS.get(a_team)
    if not c1 or not c2:
        return 1.0, ""
    lat1, lon1, lat2, lon2 = map(math.radians, [c1[0], c1[1], c2[0], c2[1]])
    km = int(12742.0 * math.asin(math.sqrt(math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)))
    return (0.97, "遠征{}km".format(km)) if km >= 800 else ((0.98, "遠征{}km".format(km)) if km >= 500 else (1.0, ""))


def fetch_recent_match_dates(official_games, stats):
    if not official_games or is_overseas_round_games(official_games, stats):
        return {}
    dates = [g[1] for g in official_games]
    min_d, max_d = (min(dates) - datetime.timedelta(days=8)).strftime("%Y-%m-%d"), (max(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    last_played = {}
    for div in ["j1", "j2", "j3", "leaguecup"]:
        html = fetch_url("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d), 10)
        if not html:
            continue
        for blk in BeautifulSoup(html, "html.parser").find_all(["tr", "li", "div", "section"]):
            txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if not (6 <= len(txt) <= 260):
                continue
            m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", txt)
            if not m_md:
                continue
            try:
                p_date = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), min(dates))
            except Exception:
                continue
            for tm in extract_two_teams_in_order(txt, stats):
                if tm not in last_played or p_date > last_played[tm]:
                    last_played[tm] = p_date
    return last_played


def fetch_jleague_live_schedule_and_lineups(official_games, stats, now_jst):
    if not official_games or is_overseas_round_games(official_games, stats):
        return {}
    dates = [g[1] for g in official_games]
    min_d, max_d = (min(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d"), (max(dates) + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    target_pairs, info_map = {(g[4], g[5]): g for g in official_games}, {}
    for div in ["j1", "j2", "j3", "leaguecup"]:
        if len(info_map) >= len(target_pairs):
            break
        html = fetch_url("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d), 12)
        if not html:
            continue
        for blk in BeautifulSoup(html, "html.parser").find_all(["tr", "li", "div", "section"]):
            txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if not (6 <= len(txt) <= 300):
                continue
            teams = extract_two_teams_in_order(txt, stats)
            if len(teams) != 2 or (teams[0], teams[1]) not in target_pairs or (teams[0], teams[1]) in info_map:
                continue
            ko_m = re.search(r"\b((?:[01]?\d|2[0-3]):[0-5]\d)\b", txt)
            d_url = ""
            for a in blk.find_all("a", href=True):
                if "/match/" in a["href"] and any(seg in a["href"] for seg in ["/live", "/preview", "/j1/", "/j2/", "/j3/", "/leaguecup/"]):
                    bh = a["href"].split("#")[0].split("?")[0]
                    d_url = bh if bh.startswith("http") else "https://www.jleague.jp" + (bh if bh.startswith("/") else "/" + bh)
                    break
            info_map[(teams[0], teams[1])] = {"ko": ko_m.group(1).zfill(5) if ko_m else "", "detail_url": d_url, "announced": any(kw in txt for kw in ["試合終了", "前半", "後半", "ハーフタイム"])}

    for pair, info in info_map.items():
        if info["announced"] or not info["detail_url"]:
            continue
        g = target_pairs[pair]
        try:
            kh, km = [int(x) for x in (info["ko"] or g[6] or "14:00").split(":")]
        except Exception:
            kh, km = 14, 0
        ko_dt = datetime.datetime(g[1].year, g[1].month, g[1].day, kh, km, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))
        if -180 <= (ko_dt - now_jst).total_seconds() / 60.0 <= 150:
            live_url = re.sub(r"/(preview|ticket|access)/?$", "/live/", info["detail_url"])
            live_url = live_url if live_url.endswith("/live/") else live_url.rstrip("/") + "/live/"
            d_html = fetch_url(live_url, 10)
            if d_html:
                d_txt = unicodedata.normalize("NFKC", BeautifulSoup(d_html, "html.parser").get_text(" ", strip=True))
                if all(p in d_txt for p in ["GK", "DF", "MF", "FW"]) and any(k in d_txt for k in ["先発メンバー", "スタメン", "スターティングメンバー", "先発"]):
                    info["announced"] = True
    return info_map


def extract_live_or_final_score_from_text(row_txt, hn="", an=""):
    """
    Jリーグ公式(/game/, search-list)・スポーツナビ速報行から試合中(live/ht)および確定(final/cancelled)スコアを抽出する。
    対応フォーマット:
      1) Jリーグ公式: "清水エスパルス 清水 3 後半 45+3分 2 ヴィッセル神戸 神戸"
      2) スポーツナビ: "J1 試合終了 清水 3 神戸 2" / "後半49分 G大阪 1 東京V 0"
      3) ハイフン区切り: "C大阪 1-2 町田 試合終了"
    """
    norm_txt = unicodedata.normalize("NFKC", row_txt or "")
    if any(kw in norm_txt for kw in ("試合中止", "開催中止", "不成立")):
        return {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止"}

    status = None
    clock = ""
    # 「販売終了」「受付終了」「配信終了」等の誤認を防止
    if "試合終了" in norm_txt or re.search(r"(?<![販売受付配信申込公開])終了", norm_txt):
        status, clock = "final", "試合終了"
    elif "ハーフタイム" in norm_txt or re.search(r"\bHT\b", norm_txt):
        status, clock = "ht", "HT"
    else:
        m_half = re.search(r"(前半|後半|延長前|延長後)\s*(\d{1,2}(?:\+\d{1,2}|\+)?\s*分?)?", norm_txt)
        if m_half:
            status = "live"
            clock = re.sub(r"\s+", "", m_half.group(1) + (m_half.group(2) or ""))
        elif any(kw in norm_txt for kw in ("LIVE", "試合中", "速報")):
            status, clock = "live", "試合中"

    if not status:
        return None

    # 括弧内の前半/PKスコア・日付・時刻・節・リーグ名(J1/J2/J3)・投票率を除去
    cleaned = re.sub(r"[\(（](?:前半|後半|PK)[^\)）]{0,16}[\)）]", " ", norm_txt)
    cleaned = re.sub(r"\b[Jj][1-3]\b|\bU-?\d{2}\b|\d{4}[年/-]\d{1,2}[月/-]\d{1,2}日?|\d{1,2}[月/]\d{1,2}日?|第\s*\d{1,2}\s*節|\b(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b|\b[012]?\d:[0-5]\d(?:\s*KO)?\b|\d+(?:\.\d+)?\s*[%％]", " ", cleaned)
    cleaned = re.sub(r"^(?:第\s*)?0?(?:[1-9]|1[0-3])(?:\s*枠)?\b", " ", cleaned.strip())

    # パターンA: Jリーグ公式 ("3 後半 45+3分 2" / "1 試合終了 2") またはハイフン ("1 - 2")
    clock_pat = r"(?:試合終了|終了|ハーフタイム|HT|(?:前半|後半|延長前|延長後)(?:\s*\d{1,2}(?:\+\d{1,2}|\+)?\s*分?)?|LIVE)"
    for pat in [
        r"(?<![A-Za-z\d.])([0-9]|1[0-5])\s*" + clock_pat + r"\s*([0-9]|1[0-5])(?![A-Za-z\d.])",
        r"(?<![A-Za-z\d.])([0-9]|1[0-5])\s*[-－ー〜~対]\s*([0-9]|1[0-5])(?![A-Za-z\d.])",
    ]:
        m = re.search(pat, cleaned)
        if m:
            hs, as_ = int(m.group(1)), int(m.group(2))
            return {
                "hs": hs, "as": as_,
                "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
                "status": status, "clock": clock
            }

    # パターンB: スポーツナビ形式 ("試合終了 清水 3 神戸 2" / "後半49分 G大阪 1 東京V 0")
    no_clock = re.sub(clock_pat, " ", cleaned)
    if hn and an:
        m_sp = re.search(r"(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])\s+\S+\s+(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])", no_clock)
        if m_sp:
            hs, as_ = int(m_sp.group(1)), int(m_sp.group(2))
            return {
                "hs": hs, "as": as_,
                "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
                "status": status, "clock": clock
            }
    nums = [int(x) for x in re.findall(r"(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])", no_clock)]
    if len(nums) == 2:
        hs, as_ = nums[0], nums[1]
        return {
            "hs": hs, "as": as_,
            "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
            "status": status, "clock": clock
        }
    return None


def match_jp_to_espn_name(jp_name, espn_name):
    """日本語チーム名とESPN英語チーム名の厳密照合"""
    en = (espn_name or "").lower()
    if not en or not jp_name:
        return False
    norm_jp = norm_team(jp_name)
    key_jp = canonical_team_key(jp_name)
    # 1) 辞書完全/部分一致
    for k, toks in TEAM_EN_TOKENS.items():
        kk = canonical_team_key(k)
        if norm_jp == k or key_jp == kk or (len(kk) >= 3 and (kk in key_jp or key_jp in kk)):
            if any(t in en for t in toks):
                return True
    # 2) ASCII英字（PSV, RB, FC等以外で3文字以上）が含まれる場合の一致
    ascii_toks = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", unicodedata.normalize("NFKC", jp_name)) if w.lower() not in ("fc", "sc", "ac", "cf", "sv", "rb", "afc")]
    if ascii_toks and all(t in en for t in ascii_toks):
        return True
    return False


def fetch_espn_live_scores(official_games, is_overseas, now_jst, actuals):
    """
    ESPN公開スコアボードAPIからリアルタイム速報（live / ht / final）を補完取得する。
    J1・欧州主要リーグ・CL/EL/ECLに対応し、確定済(final/cancelled)は絶対に上書きしない。
    """
    pending = [
        g for g in official_games
        if not is_result_entry_final(actuals.get(str(g[0])), g[2], now_jst.date())
        and g[1] <= now_jst.date() + datetime.timedelta(days=1)
    ]
    if not pending:
        return

    # 試合日±1日（UTC/JST時差吸収）のスコアボードを照会
    date_strs = sorted({
        (g[1] + datetime.timedelta(days=off)).strftime("%Y%m%d")
        for g in pending for off in (-1, 0)
        if (g[1] + datetime.timedelta(days=off)) <= now_jst.date()
    })
    if not date_strs:
        return
    date_param = "{}-{}".format(date_strs[0], date_strs[-1]) if len(date_strs) > 1 else date_strs[0]
    leagues = ESPN_OVERSEAS_LEAGUES if is_overseas else ["jpn.1", "jpn.2"]

    for lg in leagues:
        if not pending:
            break
        raw = fetch_url("https://site.api.espn.com/apis/site/v2/sports/soccer/{}/scoreboard?dates={}".format(lg, date_param), 8)
        if not raw:
            continue
        try:
            events = json.loads(raw).get("events") or []
        except Exception:
            continue

        for ev in events:
            comps = ev.get("competitions") or []
            if not comps:
                continue
            comp = comps[0]
            st_type = (comp.get("status") or {}).get("type") or {}
            state = str(st_type.get("state") or "").lower()  # pre / in / post
            if state == "pre":
                continue
            detail = str(st_type.get("shortDetail") or st_type.get("detail") or "")
            completed = bool(st_type.get("completed"))

            home_c = next((c for c in (comp.get("competitors") or []) if c.get("homeAway") == "home"), None)
            away_c = next((c for c in (comp.get("competitors") or []) if c.get("homeAway") == "away"), None)
            if not home_c or not away_c:
                continue

            h_en = ((home_c.get("team") or {}).get("displayName") or "") + " " + ((home_c.get("team") or {}).get("shortDisplayName") or "")
            a_en = ((away_c.get("team") or {}).get("displayName") or "") + " " + ((away_c.get("team") or {}).get("shortDisplayName") or "")

            for g in list(pending):
                if match_jp_to_espn_name(g[4], h_en) and match_jp_to_espn_name(g[5], a_en):
                    try:
                        hs = int(home_c.get("score"))
                        as_ = int(away_c.get("score"))
                    except Exception:
                        continue
                    if "cancel" in detail.lower() or "postpon" in detail.lower():
                        actuals[str(g[0])] = {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止"}
                    else:
                        if completed or state == "post":
                            st_val, clk = "final", "試合終了"
                        elif "HT" in detail.upper() or "HALF" in detail.upper():
                            st_val, clk = "ht", "HT"
                        else:
                            st_val, clk = "live", (detail or "試合中")
                        actuals[str(g[0])] = {
                            "hs": hs, "as": as_,
                            "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
                            "status": st_val, "clock": clk
                        }
                    pending.remove(g)
                    break


def row_matches_expected_game(row_txt, hn, an):
    norm_row = re.sub(r"[・\.\-\s]", "", unicodedata.normalize("NFKC", row_txt or "")).lower()
    hk = canonical_team_key(hn)
    ak = canonical_team_key(an)
    if not hk or not ak:
        return True
    h_tok = hk[:2] if len(hk) >= 2 else hk
    a_tok = ak[:2] if len(ak) >= 2 else ak
    return (h_tok in norm_row) or (a_tok in norm_row)


def parse_result_table_by_cells(tbl, expected_max_frame=13, expected_games=None):
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    exp_map = {g[0]: (g[4], g[5]) for g in (expected_games or [])}
    found = {}
    team_hits = 0
    for tr in direct_trs:
        cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
        if len(cells) < 4:
            continue

        f_idx = None
        for c in cells[:5]:
            m_f = re.fullmatch(r"(?:第)?0?([1-9]|1[0-4])(?:枠|\.)?", c.strip())
            if m_f:
                v = int(m_f.group(1))
                if v == 14:
                    return {}
                if 1 <= v <= expected_max_frame:
                    f_idx = v
                    break
        if f_idx is None or str(f_idx) in found:
            continue

        row_joined = " ".join(cells)
        last_c = cells[-1].strip()
        if last_c in ("*", "※", "中止", "9") or any(kw in row_joined for kw in ("試合中止", "開催中止", "不成立")):
            found[str(f_idx)] = {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止"}
            if f_idx in exp_map and row_matches_expected_game(row_joined, exp_map[f_idx][0], exp_map[f_idx][1]):
                team_hits += 1
            continue

        hs, as_, res_from_score = None, None, None
        for c in cells:
            cs = c.strip()
            if re.fullmatch(r"(?:0\d|1[0-2])-(?:0\d|[12]\d|3[01])", cs):
                continue
            m_sc = re.match(r"^([0-9]|1[0-5])\s*[-－ー]\s*([0-9]|1[0-5])(?:\s*[\(（].*[\)）])?$", cs)
            if m_sc:
                hs, as_ = int(m_sc.group(1)), int(m_sc.group(2))
                res_from_score = "1" if hs > as_ else ("0" if hs == as_ else "2")
                break

        res_cell = last_c if last_c in ("1", "0", "2") else None

        if hs is not None and as_ is not None:
            final_res = res_cell if res_cell in ("1", "0", "2") else res_from_score
            found[str(f_idx)] = {"hs": hs, "as": as_, "res": final_res, "status": "final", "clock": "公式確定"}
        elif res_cell is not None and any(c.strip() in ("-", "－", "ー") for c in cells):
            found[str(f_idx)] = {"hs": "-", "as": "-", "res": res_cell, "status": "final", "clock": "公式確定"}
        else:
            continue

        if f_idx in exp_map and row_matches_expected_game(row_joined, exp_map[f_idx][0], exp_map[f_idx][1]):
            team_hits += 1

    if exp_map and len(found) >= 1 and team_hits < max(1, (len(found) + 1) // 2):
        return {}
    return found


def parse_official_result_page(html, rid, expected_len=13, expected_games=None):
    """toto公式・楽天結果ページから該当回・該当くじ種の確定結果テーブルを抽出（table内見出し先行検出付）"""
    if not html:
        return {}
    soup = BeautifulSoup(html, "html.parser")
    full_txt = unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))
    if not re.search(r"第\s*{}\s*回".format(re.escape(str(rid))), full_txt):
        return {}

    target_lot = "miniA" if expected_len == 5 else "toto"
    cur_rid, cur_lot = "", ""
    lot_pat = r"(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto\s*GOAL2|MEGA\s*BIG|100円BIG|mini\s*BIG|BIG1000|BIG|toto)"
    lot_strict = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"\s*(?:くじ結果|結果)")
    lot_loose = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"(?:\s|$|[\(（])")
    best_by_lot = {"toto": {}, "miniA": {}}

    for el in soup.find_all(["h1", "h2", "h3", "h4", "caption", "p", "div", "th", "td", "table"]):
        if el.name != "table":
            if el.find("table") is not None:
                continue
            txt = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
            if not txt or len(txt) > 140:
                continue
            r_id, lot = classify_lot_heading(txt, lot_strict, lot_loose, allow_loose=(el.find("a") is None))
            if r_id:
                cur_rid, cur_lot = r_id, lot
        else:
            i_rid, i_lot = detect_table_internal_heading(el, lot_strict, lot_loose)
            if i_rid:
                cur_rid, cur_lot = i_rid, i_lot
            if cur_rid != str(rid) or cur_lot not in ("toto", "miniA"):
                continue
            parsed = parse_result_table_by_cells(el, expected_max_frame=expected_len, expected_games=expected_games)
            if len(parsed) > len(best_by_lot[cur_lot]):
                best_by_lot[cur_lot] = parsed

    if len(best_by_lot[target_lot]) >= expected_len:
        return best_by_lot[target_lot]

    if verify_page_round_id(soup, str(rid)):
        best_any = {}
        for tbl in soup.find_all("table"):
            parsed = parse_result_table_by_cells(tbl, expected_max_frame=expected_len, expected_games=expected_games)
            if len(parsed) > len(best_any):
                best_any = parsed
        if len(best_any) >= expected_len:
            return best_any

    return best_by_lot[target_lot]


def fetch_actual_results_for_round(rid, official_games, stats, now_jst, prev_actuals=None):
    """
    3段階リアルタイム結果取得エンジン：
    1) 公式toto・楽天totoの確定結果（最優先・status="final"）
    2) Jリーグ公式試合検索のリアルタイム速報＆終了結果（tr/li/div/section全対応・status="live"/"ht"/"final"）
    3) ESPN公開スコアボードAPI（J1・欧州主要リーグ・CL/EL/ECLのリアルタイム速報＆終了結果）
    """
    actuals = dict(prev_actuals) if isinstance(prev_actuals, dict) else {}
    for k, v in VERIFIED_ROUND_RESULTS.get(str(rid), {}).items():
        if not is_result_entry_final(actuals.get(k)):
            actuals[k] = dict(v)

    if not official_games:
        return actuals
    expected_len = len(official_games)
    all_frames = {str(g[0]) for g in official_games}
    date_map = {str(g[0]): g[2] for g in official_games}

    # 全枠が公式確定済（status="final"/"cancelled"）なら通信不要。live/htは必ず再取得！
    if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date()) for f in all_frames):
        return actuals

    min_match_date = min(g[1] for g in official_games)
    if now_jst.date() < min_match_date - datetime.timedelta(days=1):
        return actuals

    dates_needed = [g[1] for g in official_games if g[1] <= now_jst.date()]
    if dates_needed:
        min_dt_val = min(dates_needed)
        min_d = min_dt_val.strftime("%Y-%m-%d")
        max_d = max(dates_needed).strftime("%Y-%m-%d")
        yr = min_dt_val.year - 1 if min_dt_val.month <= 3 else min_dt_val.year

        # 1) toto公式・楽天totoの確定結果
        official_result_urls = [
            "https://store.toto-dream.com/dcs/subos/screen/pi04/spin011/PGSPIN01101LnkHoldCntLotResultLsttoto.form?holdCntId={}".format(rid),
            "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId={}&meetingFiscalYear={}".format(rid, "06" if expected_len == 5 else "01", yr),
            "https://toto.rakuten.co.jp/toto/result/{}/".format(rid),
            "https://toto.rakuten.co.jp/minitoto/result/{}/".format(rid),
        ]
        for u in official_result_urls:
            if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date()) for f in all_frames):
                break
            html = fetch_url(u, 12)
            if not html:
                continue
            parsed = parse_official_result_page(html, rid, expected_len=expected_len, expected_games=official_games)
            for fk, fv in parsed.items():
                if fk in all_frames:
                    cur = actuals.get(fk)
                    if not is_result_entry_final(cur, date_map.get(fk, ""), now_jst.date()) or (isinstance(cur, dict) and cur.get("hs") == "-" and fv.get("hs") != "-"):
                        actuals[fk] = fv

        if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date()) for f in all_frames):
            return actuals

        # 2) Jリーグ公式(/game/・search-list) ＋ スポーツナビ速報からのリアルタイム速報＆確定結果
        is_ov = is_overseas_round_games(official_games, stats)
        pending_jl = {
            g[0]: (g[4], g[5])
            for g in official_games
            if g[1] <= now_jst.date() and not is_result_entry_final(actuals.get(str(g[0])), g[2], now_jst.date())
        }
        if pending_jl and not is_ov:
            jl_live_urls = []
            for div in ["j1", "j2", "j3"]:
                jl_live_urls.append("https://www.jleague.jp/{}/game/".format(div))
                jl_live_urls.append("https://soccer.yahoo.co.jp/jleague/category/{}/schedule/".format(div))
            for div in ["j1", "j2", "j3", "leaguecup"]:
                jl_live_urls.append("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d))

            for jl_u in jl_live_urls:
                if not pending_jl:
                    break
                html = fetch_url(jl_u, 10)
                if not html:
                    continue
                soup = BeautifulSoup(html, "html.parser")
                for blk in soup.find_all(["tr", "li", "div", "section", "a"]):
                    if blk.name == "tr" and blk.find("table") is not None:
                        continue
                    txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
                    if not (6 <= len(txt) <= 260):
                        continue
                    teams = extract_two_teams_from_tr(blk, stats) if blk.name == "tr" else extract_two_teams_in_order(txt, stats)
                    if len(teams) != 2:
                        continue
                    thk, tak = canonical_team_key(teams[0]), canonical_team_key(teams[1])
                    for f_idx, (hn, an) in list(pending_jl.items()):
                        if thk == canonical_team_key(hn) and tak == canonical_team_key(an):
                            sc = extract_live_or_final_score_from_text(txt, hn, an)
                            if sc:
                                actuals[str(f_idx)] = sc
                                if sc["status"] in ("final", "cancelled"):
                                    del pending_jl[f_idx]
                                break

    # 3) ESPN公開スコアボードAPIによるリアルタイム速報補完（海外戦・J1戦）
    if not all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date()) for f in all_frames):
        fetch_espn_live_scores(official_games, is_overseas_round_games(official_games, stats), now_jst, actuals)

    return actuals


def update_existing_rounds_actual_results(rounds_dict, stats, now_jst, skip_rids=None):
    today = now_jst.date()
    skip_set = set(skip_rids or [])
    for rk, r_obj in rounds_dict.items():
        if not isinstance(r_obj, dict) or not r_obj.get("matches"):
            continue
        m_rid = re.search(r"第(\d{4})回", rk + " " + str(r_obj.get("title", "")))
        if not m_rid or m_rid.group(1) in skip_set:
            continue
        games = []
        for m in r_obj["matches"]:
            if not isinstance(m, dict):
                continue
            m_date = today
            if m.get("match_date"):
                try:
                    m_date = datetime.date.fromisoformat(str(m["match_date"])[:10])
                except Exception:
                    pass
            else:
                m_md = re.search(r"(\d{1,2})月(\d{1,2})日", m.get("analysis", ""))
                if m_md:
                    try:
                        m_date = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), today)
                    except Exception:
                        pass
            games.append((int(m.get("f", 0)), m_date, m_date.strftime("%Y-%m-%d"), "", m.get("h", ""), m.get("a", ""), m.get("ko") or ""))
        r_obj["actual_results"] = fetch_actual_results_for_round(m_rid.group(1), games, stats, now_jst, r_obj.get("actual_results", {}))


def get_club_stats_by_league():
    league_rows, totals, seen = {"J1": [], "J2": [], "J3": []}, {"J1": [0, 0], "J2": [0, 0], "J3": [0, 0]}, set()
    for url, div in [("https://www.jleague.jp/standings/j1/", "J1"), ("https://www.jleague.jp/standings/j2/", "J2"), ("https://www.jleague.jp/standings/j3/", "J3")]:
        html = fetch_url(url)
        if not html:
            continue
        for tr in BeautifulSoup(html, "html.parser").find_all("tr"):
            if tr.find("table") is not None:
                continue
            cells = [unicodedata.normalize("NFKC", c.get_text(strip=True)) for c in tr.find_all(["td", "th"])]
            nums, txts = [], []
            for x in cells:
                nx = x.replace("−", "-").replace("－", "-").replace("＋", "+")
                if re.fullmatch(r"[+-]?\d+", nx):
                    nums.append(int(nx))
                elif x:
                    txts.append(x)
            if len(nums) >= 8 and txts:
                rk, pts, pl, w, d, l, gf, ga = nums[0], nums[1], nums[2], nums[3], nums[4], nums[5], nums[6], nums[7]
                if pl <= 0 or (w + d + l) != pl or gf < 0 or ga < 0 or rk <= 0 or rk > 30 or pts < 0 or pts > pl * 3 + 12:
                    continue
                if len(nums) >= 9 and nums[8] != (gf - ga):
                    continue
                t = ""
                for cand in txts:
                    nt = norm_team(cand)
                    if is_known_jleague_team(nt):
                        t = nt
                        break
                if not t:
                    for cand in txts:
                        nt = norm_team(cand)
                        if is_valid_team_name(nt) and not re.search(r"^[↑↓→←▲▼・\-]+", cand):
                            t = nt
                            break
                if not t or t in seen:
                    continue
                seen.add(t)
                totals[div][0] += gf; totals[div][1] += pl
                fm = re.search(r"([WDL勝分敗○△●]{5})", re.sub(r"\s+", "", "".join(cells)))
                if fm:
                    fpts = sum(3 if ch in "W勝○" else (1 if ch in "D分△" else 0) for ch in fm.group(1))
                    rm, rtag = round(0.90 + (fpts / 15.0) * 0.20, 3), "・直近5戦{}/15pt".format(fpts)
                else:
                    rm, rtag = 1.0, ""
                league_rows[div].append((t, div, rk, pts, pl, w, d, l, gf, ga, rm, rtag))

    stats = {}
    for div, rows in league_rows.items():
        l_avg = round(totals[div][0] / max(1, totals[div][1]), 3) if totals[div][1] > 0 else 1.30
        for (t, div, rk, pts, pl, w, d, l, gf, ga, rm, rtag) in rows:
            fh = math.sqrt(rm)
            stats[t] = {
                "div": div, "l_avg": l_avg, "pl": pl, "rk": rk, "form_mult": rm,
                "atk": round(((gf + 6.0 * l_avg) / (pl + 6.0)) * fh, 3),
                "def_v": round(((ga + 6.0 * l_avg) / (pl + 6.0)) / fh, 3),
                "draw_rate": round((d + 1.5) / (pl + 6.0), 3),
                "trend": "[{} {}位{}] 勝点{}/{}勝{}分{}敗".format(div, rk, rtag, pts, w, d, l)
            }
    return stats


def check_weather(home_team, iso_d):
    coords = STADIUM_COORDS.get(home_team)
    if not coords:
        return 1.0, "晴/曇"
    raw = fetch_url("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&daily=precipitation_sum,wind_speed_10m_max&timezone=Asia%2FTokyo&start_date={}&end_date={}".format(coords[0], coords[1], iso_d, iso_d), 8)
    try:
        daily = json.loads(raw).get("daily", {}) if raw else {}
        prec, wind = (daily.get("precipitation_sum") or [0])[0] or 0, (daily.get("wind_speed_10m_max") or [0])[0] or 0
        if prec >= 15.0: return 0.92, "強雨({}mm)".format(round(prec, 1))
        if prec >= 8.0: return 0.96, "雨({}mm)".format(round(prec, 1))
        if wind >= 36.0: return 0.93, "強風({}km/h)".format(round(wind))
    except Exception:
        pass
    return 1.0, "晴/曇"


def evaluate_lineup_status(m_date, ko_str, now_jst, live_confirmed=False):
    if live_confirmed:
        return True, "✓スタメン発表済({}KO | 公式確認)".format(ko_str or "時刻未定")
    if not ko_str:
        if now_jst.date() > m_date:
            return True, "✓試合日経過"
        return False, "⏳スタメン未発表(KO時刻未定)"
    try:
        kh, km = [int(x) for x in ko_str.split(":")]
    except Exception:
        return False, "⏳スタメン未発表(KO時刻未定)"
    ko_dt = datetime.datetime(m_date.year, m_date.month, m_date.day, kh, km, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))
    if (ko_dt - now_jst).total_seconds() / 60.0 <= 125:
        return True, "✓スタメン発表済({}KO | 発表時刻経過)".format(ko_str)
    return False, "⏳スタメン未発表({}KO)".format(ko_str)


def calc_vote_league_dc(h_lam, a_lam, pair_draw_rate=0.25):
    rho = max(-0.16, min(-0.06, -0.12 + (h_lam + a_lam - 2.6) * 0.02 + max(-0.04, min(0.02, (0.25 - pair_draw_rate) * 0.35))))
    p1 = p0 = p2 = 0.0
    for i in range(7):
        for j in range(7):
            p = ((h_lam ** i) * math.exp(-h_lam) / math.factorial(i)) * ((a_lam ** j) * math.exp(-a_lam) / math.factorial(j))
            if i == 0 and j == 0: p *= max(0.1, 1.0 - h_lam * a_lam * rho)
            elif i == 1 and j == 0: p *= max(0.1, 1.0 + a_lam * rho)
            elif i == 0 and j == 1: p *= max(0.1, 1.0 + h_lam * rho)
            elif i == 1 and j == 1: p *= max(0.1, 1.0 - rho)
            if i > j: p1 += p
            elif i == j: p0 += p
            else: p2 += p
    tot = max(1e-6, p1 + p0 + p2)
    r1, r2 = round((p1 / tot) * 100, 1), round((p2 / tot) * 100, 1)
    return [r1, round(max(5.0, 100.0 - r1 - r2), 1), r2]


def infer_lambda_from_market(mkt_v, base_total=2.65):
    if not mkt_v or len(mkt_v) != 3:
        return 1.38, 1.18
    s = max(1.0, sum(mkt_v))
    p1 = max(0.04, mkt_v[0] / s)
    p0 = max(0.08, mkt_v[1] / s)
    p2 = max(0.04, mkt_v[2] / s)
    w1, w2 = p1 ** 0.72, p2 ** 0.72
    ratio = w1 / max(0.05, w1 + w2)
    adj_total = max(2.15, min(2.95, base_total * (1.0 - (p0 - 0.25) * 0.6)))
    h_lam = round(max(0.45, min(2.75, adj_total * (0.22 + 0.56 * ratio))), 2)
    a_lam = round(max(0.40, min(2.60, adj_total * (0.78 - 0.56 * ratio))), 2)
    return h_lam, a_lam


def build_round_predictions(official_games, stats, home_adv, r_num, deadline, mkt_votes, actuals, jleague_info, now_jst, g3_frames, recent_dates, verified_cnt):
    wds, udates = ["月", "火", "水", "木", "金", "土", "日"], []
    for g in sorted(official_games, key=lambda x: x[1]):
        d = g[3].split(" ")[0]
        if d not in udates:
            udates.append(d)
    d_label = "・".join(udates[:2])
    eff_home = max(1.04, min(1.14, float(home_adv)))
    away_adv = round(2.00 - eff_home, 3)
    is_overseas = is_overseas_round_games(official_games, stats)

    matches = []
    for g in official_games:
        f_idx, m_date, iso_d, _, hn, an = g[0], g[1], g[2], g[3], g[4], g[5]
        jl = (jleague_info or {}).get((hn, an), {})
        raw_ko = jl.get("ko") or (g[6] if len(g) > 6 and g[6] else "")
        ds_fixed = "{}月{}日({}) {}".format(m_date.month, m_date.day, wds[m_date.weekday()], raw_ko or "時刻未定")
        mkt_v, risk_tags = mkt_votes.get(f_idx), []
        v_is_official = bool(mkt_v)

        if hn in stats and an in stats:
            hs, as_ = stats[hn], stats[an]
            l_avg = (hs["l_avg"] + as_["l_avg"]) / 2.0
            tv = {"J1": 1.00, "J2": 0.88, "J3": 0.78}
            tr = tv.get(hs["div"], 1.00) / max(0.5, tv.get(as_["div"], 1.00))
            w_mult, w_label = check_weather(hn, iso_d)
            t_mult, t_tag = calc_travel_penalty(hn, an)
            is_ann, lu_tag = evaluate_lineup_status(m_date, raw_ko, now_jst, bool(jl.get("announced", False)))

            h_rel = hs["atk"] * (as_["def_v"] / l_avg) * eff_home * w_mult * math.sqrt(tr)
            a_rel = as_["atk"] * (hs["def_v"] / l_avg) * away_adv * w_mult * t_mult / math.sqrt(tr)

            if hs["div"] == as_["div"] and min(hs["pl"], as_["pl"]) >= 30:
                if hs["rk"] >= 16 and 7 <= as_["rk"] <= 13:
                    h_rel *= 1.04; a_rel *= 0.97; risk_tags.append("残留必死(H)")
                elif as_["rk"] >= 16 and 7 <= hs["rk"] <= 13:
                    a_rel *= 1.04; h_rel *= 0.97; risk_tags.append("残留必死(A)")

            pair_dr = round((hs["draw_rate"] + as_["draw_rate"]) / 2.0, 3)
            if pair_dr >= 0.28:
                mid, sh = (h_rel + a_rel) / 2.0, min(0.18, (pair_dr - 0.26) * 1.5)
                h_rel = h_rel * (1.0 - sh) + mid * sh
                a_rel = a_rel * (1.0 - sh) + mid * sh
                risk_tags.append("ドロー警戒({}%)".format(int(pair_dr * 100)))

            for side, tm in [("H", hn), ("A", an)]:
                pd = (recent_dates or {}).get(tm)
                if pd and pd < m_date:
                    rd = (m_date - pd).days - 1
                    if rd <= 2:
                        if side == "H": h_rel *= 0.88; a_rel *= 1.10
                        else: a_rel *= 0.88; h_rel *= 1.10
                        risk_tags.append("過密疲労({}:中{}日)".format(side, max(0, rd)))
                    elif rd == 3:
                        if side == "H": h_rel *= 0.94; a_rel *= 1.05
                        else: a_rel *= 0.94; h_rel *= 1.05
                        risk_tags.append("過密疲労({}:中3日)".format(side))

            if m_date.month in (11, 12, 1, 2):
                h_rel *= 0.94; a_rel *= 0.94
            if hs["def_v"] < hs["l_avg"] * 0.88 and as_["def_v"] < as_["l_avg"] * 0.88:
                risk_tags.append("堅守ロースコア")

            h_lam, a_lam = round(max(0.35, min(3.10, h_rel)), 2), round(max(0.30, min(2.90, a_rel)), 2)
            ana = "[{} | 天候:{}{}{} | {}] H:{} {} / A:{} {}".format(ds_fixed, w_label, (" / " + t_tag if t_tag else ""), (" / " + "・".join(risk_tags) if risk_tags else ""), lu_tag, hn, hs["trend"], an, as_["trend"])
        else:
            pair_dr = 0.25
            is_ann, lu_tag = evaluate_lineup_status(m_date, raw_ko, now_jst, False)
            h_lam, a_lam = infer_lambda_from_market(mkt_v)
            risk_tags.append("海外戦")
            ana = "[{} | 海外対象試合 | {}] 市場デバイアス較正モデル適用".format(ds_fixed, lu_tag)

        matches.append({
            "f": f_idx, "grp": "A" if f_idx <= 5 else ("B" if f_idx <= 10 else "C"),
            "match_date": iso_d,
            "h": hn, "a": an, "v": mkt_v if v_is_official else calc_vote_league_dc(h_lam, a_lam, pair_dr),
            "v_is_official": v_is_official, "ko": raw_ko, "lineup_confirmed": is_ann,
            "pair_draw_rate": pair_dr, "risk_tags": risk_tags,
            "h_xg": h_lam, "h_xga": a_lam, "a_xg": a_lam, "a_xga": h_lam, "analysis": ana
        })

    tag_ov = " [海外]" if is_overseas else ""
    rk = "{}{} (開催: {} / {})".format(r_num, tag_ov, d_label, deadline)
    return rk, {
        "title": "{}{} | 開催日: {} | 締切: {} (公式指定全{}試合)".format(r_num, tag_ov, d_label, deadline, len(matches)),
        "is_overseas": is_overseas, "verified_sources": verified_cnt,
        "goal3_frames": g3_frames if len(g3_frames) == 3 else [1, 2, 3],
        "matches": matches, "actual_results": actuals or {}
    }


def embed_data_into_html(out_data):
    if not os.path.exists(HTML_FILE):
        return
    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()
    pin = os.environ.get("APP_PIN", "").strip()
    if pin:
        pin_hash = hashlib.sha256(pin.encode("utf-8")).hexdigest()
        html = re.sub(
            r'const\s+INJECTED_PIN_HASH\s*=\s*"[^"]*";',
            'const INJECTED_PIN_HASH = "{}";'.format(pin_hash),
            html
        )
    safe_json = json.dumps(out_data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    rep = "<!-- EMBEDDED_DATA_START -->\n  <script id=\"embedded-toto-data\">window.__EMBEDDED_TOTO_DATA__ = " + safe_json + ";</script>\n  <!-- EMBEDDED_DATA_END -->"
    if "<!-- EMBEDDED_DATA_START -->" in html and "<!-- EMBEDDED_DATA_END -->" in html:
        html = re.sub(r"<!-- EMBEDDED_DATA_START -->.*?<!-- EMBEDDED_DATA_END -->", lambda _: rep, html, flags=re.DOTALL)
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print("[EMBEDDED] Current round set to:", out_data.get("current_round"))


def main():
    now_jst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    today = now_jst.date()
    existing = load_existing_data()
    st = get_club_stats_by_league() or (existing.get("club_stats") if isinstance(existing.get("club_stats"), dict) else {})
    rounds = dict(existing.get("rounds", {}))

    official_rounds = fetch_all_official_rounds(st, today, rounds)
    upcoming_by_deadline = []
    latest_rk = ""
    processed_rids = set()

    for (rid, r_num, deadline, games, g3_frames, _min_d, max_d, verified_cnt) in official_rounds:
        processed_rids.add(rid)
        prev_actuals = {}
        prev_obj = None
        prev_key = ""
        prev_votes = {}
        for old_k, old_v in list(rounds.items()):
            if old_k.startswith(r_num) and isinstance(old_v, dict):
                old_act = old_v.get("actual_results")
                if isinstance(old_act, dict):
                    prev_actuals.update(old_act)
                old_matches = old_v.get("matches") if isinstance(old_v.get("matches"), list) else []
                if len(old_matches) == len(games):
                    prev_obj = old_v
                    prev_key = old_k
                    for pm in old_matches:
                        if isinstance(pm, dict) and pm.get("v_is_official") and isinstance(pm.get("v"), list) and len(pm["v"]) == 3:
                            prev_votes[int(pm.get("f", 0))] = pm["v"]
                del rounds[old_k]

        dl_dt = parse_deadline_dt(deadline)
        ko_dts = []
        for g in games:
            if len(g) > 6 and g[6]:
                try:
                    kh, km = [int(x) for x in g[6].split(":")]
                    ko_dts.append(datetime.datetime(g[1].year, g[1].month, g[1].day, kh, km, tzinfo=datetime.timezone(datetime.timedelta(hours=9))))
                except Exception:
                    pass
        first_ko_dt = min(ko_dts) if ko_dts else None
        is_closed = bool((dl_dt and dl_dt <= now_jst) or (first_ko_dt and first_ko_dt <= now_jst) or (max_d < today))
        act = fetch_actual_results_for_round(rid, games, st, now_jst, prev_actuals)

        if is_closed and prev_obj is not None:
            if not prev_votes:
                is_ov_frozen = is_overseas_round_games(games, st)
                late_mkt = get_official_vote_rates(rid, is_overseas=is_ov_frozen, is_mini_only=(len(games) == 5))
                for pm in prev_obj.get("matches", []):
                    if not isinstance(pm, dict):
                        continue
                    f_no = int(pm.get("f", 0))
                    if f_no in late_mkt:
                        pm["v"] = late_mkt[f_no]
                        pm["v_is_official"] = True
                        if is_ov_frozen or "海外戦" in (pm.get("risk_tags") or []):
                            hl, al = infer_lambda_from_market(late_mkt[f_no])
                            pm["h_xg"], pm["h_xga"], pm["a_xg"], pm["a_xga"] = hl, al, al, hl
            prev_obj["actual_results"] = act
            date_by_f = {g[0]: g[2] for g in games}
            for pm in prev_obj.get("matches", []):
                if isinstance(pm, dict) and not pm.get("match_date") and pm.get("f") in date_by_f:
                    pm["match_date"] = date_by_f[pm["f"]]
            if prev_obj.get("goal3_frames") in (None, [1, 2, 3]) and len(g3_frames) == 3:
                prev_obj["goal3_frames"] = g3_frames
            final_key = prev_key
            if "公式スケジュール準拠" in prev_key and deadline != "公式スケジュール準拠":
                final_key = prev_key.replace("公式スケジュール準拠", deadline)
                prev_obj["title"] = str(prev_obj.get("title", "")).replace("公式スケジュール準拠", deadline)
            rounds[final_key] = prev_obj
            latest_rk = final_key
            print("[FROZEN] {}: 締切済のため試合前予想を保持（速報/確定 {}/{}試合）".format(r_num, len(act), len(games)))
            continue

        is_ov = is_overseas_round_games(games, st)
        mkt = get_official_vote_rates(rid, is_overseas=is_ov, is_mini_only=(len(games) == 5))
        for pf, pv in prev_votes.items():
            mkt.setdefault(pf, pv)

        jl = fetch_jleague_live_schedule_and_lineups(games, st, now_jst)
        rd = fetch_recent_match_dates(games, st)

        rk, obj = build_round_predictions(games, st, DEFAULT_HOME_ADV, r_num, deadline, mkt, act, jl, now_jst, g3_frames, rd, verified_cnt)
        rounds[rk] = obj
        latest_rk = rk
        if dl_dt and dl_dt > now_jst:
            upcoming_by_deadline.append((dl_dt, rk))
        elif not is_closed and dl_dt is None and max_d >= today:
            upcoming_by_deadline.append((datetime.datetime(max_d.year, max_d.month, max_d.day, 23, 59, tzinfo=datetime.timezone(datetime.timedelta(hours=9))), rk))

    # official_roundsで処理済みの回を重複再クロールしないようskip_ridsを渡す
    update_existing_rounds_actual_results(rounds, st, now_jst, skip_rids=processed_rids)
    sorted_keys = sorted(rounds.keys(), key=lambda k: int(re.search(r"第(\d{4})回", k).group(1)) if re.search(r"第(\d{4})回", k) else 9999)
    rounds = {k: rounds[k] for k in sorted_keys}

    seen_up = {rk for _, rk in upcoming_by_deadline}
    for rk, r_obj in rounds.items():
        if rk in seen_up or not isinstance(r_obj, dict):
            continue
        dl_dt = parse_deadline_dt(rk + " " + str(r_obj.get("title", "")))
        if dl_dt and dl_dt > now_jst:
            upcoming_by_deadline.append((dl_dt, rk))
        elif dl_dt is None and isinstance(r_obj.get("matches"), list) and r_obj["matches"]:
            acts = r_obj.get("actual_results") if isinstance(r_obj.get("actual_results"), dict) else {}
            if len(acts) == 0:
                mdates = []
                for m in r_obj["matches"]:
                    if isinstance(m, dict) and m.get("match_date"):
                        try:
                            mdates.append(datetime.date.fromisoformat(str(m["match_date"])[:10]))
                        except Exception:
                            pass
                if mdates and min(mdates) > today:
                    mx = max(mdates)
                    upcoming_by_deadline.append((datetime.datetime(mx.year, mx.month, mx.day, 23, 59, tzinfo=datetime.timezone(datetime.timedelta(hours=9))), rk))
    upcoming_by_deadline.sort(key=lambda x: x[0])
    cur_rk = upcoming_by_deadline[0][1] if upcoming_by_deadline else (latest_rk or existing.get("current_round", ""))
    if cur_rk not in rounds and sorted_keys:
        cur_rk = sorted_keys[-1]

    out_data = {
        "current_round": cur_rk,
        "last_updated": now_jst.strftime("%Y-%m-%d %H:%M JST"),
        "model_params": {"home_adv": DEFAULT_HOME_ADV, "version": "v7_2_live_verified"},
        "club_stats": st,
        "rounds": rounds
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(out_data, f, ensure_ascii=False, indent=2, allow_nan=False)
    embed_data_into_html(out_data)


if __name__ == "__main__":
    main()
