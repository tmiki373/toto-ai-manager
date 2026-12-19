import json
import math
import os
import re
import hashlib
import datetime
import statistics
import unicodedata
import gzip
import urllib.request
from bs4 import BeautifulSoup

DATA_FILE = "data.json"
HTML_FILE = "index.html"
DEFAULT_HOME_ADV = 1.07  # v8.1 ライブ速報停止バグ修正（downgrade時結果スキップ解消・速報マージ優劣判定・ESPN短縮名&2部補完）

# J1〜J3全60クラブ（＋昇格候補）のスタジアム座標
STADIUM_COORDS = {
    "札幌": (43.015, 141.410), "八戸": (40.535, 141.464), "仙台": (38.319, 140.881),
    "秋田": (39.725, 140.095), "山形": (38.336, 140.378), "福島": (37.731, 140.369),
    "いわき": (37.001, 140.854), "鹿島": (35.992, 140.640), "水戸": (36.345, 140.412),
    "栃木C": (36.326, 139.678), "栃木SC": (36.473, 139.858), "群馬": (36.413, 139.052),
    "浦和": (35.903, 139.717), "大宮": (35.916, 139.633), "千葉": (35.577, 140.123),
    "柏": (35.848, 139.975), "FC東京": (35.664, 139.527), "東京V": (35.664, 139.527),
    "町田": (35.592, 139.439), "川崎F": (35.585, 139.652), "横浜FM": (35.510, 139.606),
    "横浜FC": (35.469, 139.603), "相模原": (35.534, 139.327), "湘南": (35.343, 139.341),
    "甲府": (35.622, 138.589), "松本": (36.179, 137.917), "長野": (36.580, 138.169),
    "新潟": (37.882, 139.059), "富山": (36.647, 137.194), "金沢": (36.609, 136.634),
    "清水": (34.984, 138.481), "磐田": (34.725, 137.878), "藤枝": (34.869, 138.237),
    "沼津": (35.148, 138.868), "名古屋": (35.084, 137.170), "岐阜": (35.442, 136.766),
    "京都": (35.016, 135.586), "滋賀": (35.025, 135.955), "G大阪": (34.802, 135.538),
    "C大阪": (34.614, 135.518), "FC大阪": (34.681, 135.626), "神戸": (34.656, 135.169),
    "奈良": (34.696, 135.829), "鳥取": (35.457, 134.221), "岡山": (34.680, 133.918),
    "広島": (34.402, 132.454), "山口": (34.156, 131.442), "讃岐": (34.287, 133.784),
    "徳島": (34.168, 134.617), "愛媛": (33.767, 132.797), "今治": (34.041, 132.969),
    "高知": (33.541, 133.504), "福岡": (33.585, 130.460), "北九州": (33.890, 130.888),
    "鳥栖": (33.371, 130.520), "長崎": (32.755, 129.865), "熊本": (32.837, 130.800),
    "大分": (33.200, 131.657), "宮崎": (32.029, 131.464), "鹿児島": (31.564, 130.561),
    "琉球": (26.306, 127.781)
}

# 屋根付きスタジアム（完全屋内・開閉式屋根で強雨・強風ペナルティを除外）
INDOOR_STADIUM_TEAMS = {"札幌"}
RETRACTABLE_ROOF_TEAMS = {"神戸", "名古屋", "大分"}

TEAM_ALIAS_MAP = {
    "北海道コンサドーレ札幌": "札幌", "コンサドーレ札幌": "札幌", "ヴァンラーレ八戸": "八戸",
    "ベガルタ仙台": "仙台", "ブラウブリッツ秋田": "秋田", "モンテディオ山形": "山形",
    "福島ユナイテッドFC": "福島", "いわきFC": "いわき", "鹿島アントラーズ": "鹿島",
    "水戸ホーリーホック": "水戸", "栃木シティFC": "栃木C", "栃木シティ": "栃木C",
    "栃木SC": "栃木SC", "栃木": "栃木SC", "ザスパ群馬": "群馬", "ザスパクサツ群馬": "群馬",
    "浦和レッズ": "浦和", "浦和レッドダイヤモンズ": "浦和",
    "RB大宮アルディージャ": "大宮", "大宮アルディージャ": "大宮", "RB大宮": "大宮",
    "ジェフユナイテッド市原・千葉": "千葉", "ジェフユナイテッド千葉": "千葉",
    "柏レイソル": "柏", "FC東京": "FC東京", "F東京": "FC東京",
    "東京ヴェルディ": "東京V", "東京V": "東京V", "FC町田ゼルビア": "町田",
    "川崎フロンターレ": "川崎F", "川崎": "川崎F",
    "横浜F・マリノス": "横浜FM", "横浜Fマリノス": "横浜FM", "横浜FM": "横浜FM", "横浜M": "横浜FM",
    "横浜FC": "横浜FC", "SC相模原": "相模原", "湘南ベルマーレ": "湘南",
    "ヴァンフォーレ甲府": "甲府", "松本山雅FC": "松本", "AC長野パルセイロ": "長野",
    "アルビレックス新潟": "新潟", "カターレ富山": "富山", "ツエーゲン金沢": "金沢",
    "清水エスパルス": "清水", "ジュビロ磐田": "磐田", "藤枝MYFC": "藤枝",
    "アスルクラロ沼津": "沼津", "名古屋グランパス": "名古屋", "FC岐阜": "岐阜",
    "京都サンガF.C.": "京都", "京都サンガFC": "京都", "レイラック滋賀": "滋賀",
    "ガンバ大阪": "G大阪", "セレッソ大阪": "C大阪", "FC大阪": "FC大阪",
    "ヴィッセル神戸": "神戸", "奈良クラブ": "奈良", "ガイナーレ鳥取": "鳥取",
    "ファジアーノ岡山": "岡山", "サンフレッチェ広島": "広島", "レノファ山口FC": "山口",
    "カマタマーレ讃岐": "讃岐", "徳島ヴォルティス": "徳島", "愛媛FC": "愛媛",
    "FC今治": "今治", "高知ユナイテッドSC": "高知", "アビスパ福岡": "福岡",
    "ギラヴァンツ北九州": "北九州", "サガン鳥栖": "鳥栖",
    "V・ファーレン長崎": "長崎", "Vファーレン長崎": "長崎", "ロアッソ熊本": "熊本",
    "大分トリニータ": "大分", "テゲバジャーロ宮崎": "宮崎",
    "鹿児島ユナイテッドFC": "鹿児島", "FC琉球": "琉球"
}

# ESPN速報API照合用（固有トークン指定＋誤一致除外ルール対応）
TEAM_EN_TOKENS = {
    # J1 / J2 / J3
    "鹿島": ["kashima", "antlers"], "浦和": ["urawa", "red diamonds"], "柏": ["kashiwa", "reysol"],
    "FC東京": ["fc tokyo"], "東京V": ["tokyo verdy", "verdy"], "町田": ["machida", "zelvia"],
    "川崎F": ["kawasaki", "frontale"], "横浜FM": ["marinos", "yokohama f."], "横浜FC": ["yokohama fc"],
    "湘南": ["shonan", "bellmare"], "新潟": ["albirex", "niigata"], "清水": ["shimizu", "s-pulse"],
    "名古屋": ["nagoya", "grampus"], "京都": ["kyoto", "sanga"], "G大阪": ["gamba osaka"],
    "C大阪": ["cerezo osaka"], "FC大阪": ["fc osaka"], "神戸": ["vissel", "kobe"],
    "岡山": ["fagiano", "okayama"], "広島": ["sanfrecce", "hiroshima"], "福岡": ["avispa", "fukuoka"],
    "札幌": ["consadole", "sapporo"], "鳥栖": ["sagan", "tosu"], "磐田": ["jubilo", "iwata"],
    "千葉": ["jef united", "chiba"], "水戸": ["mito", "hollyhock"], "長崎": ["v-varen", "nagasaki"],
    "仙台": ["vegalta", "sendai"], "いわき": ["iwaki"], "徳島": ["tokushima", "vortis"],
    "山形": ["montedio", "yamagata"], "八戸": ["vanraure", "hachinohe"], "大宮": ["omiya", "ardija"],
    "今治": ["imabari"], "甲府": ["ventforet", "kofu"], "富山": ["kataller", "toyama"],
    "藤枝": ["fujieda"], "大分": ["oita", "trinita"], "宮崎": ["tegevajaro", "miyazaki"],
    "秋田": ["blaublitz", "akita"], "栃木C": ["tochigi city"], "栃木SC": ["tochigi sc"],
    "山口": ["renofa", "yamaguchi"], "愛媛": ["ehime"], "熊本": ["roasso", "kumamoto"],
    "鹿児島": ["kagoshima"], "琉球": ["ryukyu"], "福島": ["fukushima"], "相模原": ["sagamihara"],
    "奈良": ["nara club"], "群馬": ["thespakusatsu", "gunma"], "松本": ["matsumoto yamaga"],
    "長野": ["nagano parceiro"], "金沢": ["zweigen", "kanazawa"], "沼津": ["azul claro", "numazu"],
    "岐阜": ["fc gifu"], "鳥取": ["gainare", "tottori"], "讃岐": ["kamatamare", "sanuki"],
    "高知": ["kochi united"], "北九州": ["giravanz", "kitakyushu"],
    # プレミアリーグ
    "アーセナル": ["arsenal"], "リヴァプール": ["liverpool"], "リバプール": ["liverpool"],
    "マンチェスターシティ": ["manchester city", "man city"], "マンチェスターC": ["manchester city", "man city"], "マンC": ["manchester city", "man city"],
    "マンチェスターユナイテッド": ["manchester united", "man utd"], "マンチェスターU": ["manchester united", "man utd"], "マンU": ["manchester united", "man utd"],
    "チェルシー": ["chelsea"], "トッテナム": ["tottenham", "spurs"], "トットナム": ["tottenham", "spurs"],
    "アストン": ["aston villa"], "ニューカッスル": ["newcastle"], "ブライトン": ["brighton"],
    "ウェストハム": ["west ham"], "クリスタルパレス": ["crystal palace"], "クリスタルハ": ["crystal palace"], "ブレントフォード": ["brentford"],
    "フラム": ["fulham"], "フルアム": ["fulham"], "ボーンマス": ["bournemouth"],
    "エヴァートン": ["everton"], "エバートン": ["everton"], "ノッティンガム": ["nottingham"], "ノッティンカ": ["nottingham"],
    "ウルヴァーハンプトン": ["wolverhampton", "wolves"], "ウルブス": ["wolverhampton", "wolves"], "ウルブズ": ["wolverhampton", "wolves"],
    "レスター": ["leicester"], "イプスウィッチ": ["ipswich"], "サウサンプトン": ["southampton"],
    "リーズ": ["leeds"], "バーンリー": ["burnley"], "サンダーランド": ["sunderland"],
    # ブンデスリーガ
    "バイエルン": ["bayern"], "Bミュンヘン": ["bayern"], "ドルトムント": ["dortmund"],
    "レヴァークーゼン": ["leverkusen"], "レバークーゼン": ["leverkusen"], "Bレバークーゼン": ["leverkusen"], "バイヤ": ["leverkusen"], "シャルケ": ["schalke"],
    "ライプツィヒ": ["leipzig"], "シュツットガルト": ["stuttgart"], "シュトゥットガルト": ["stuttgart"],
    "フランクフルト": ["frankfurt"], "Eフランクフルト": ["frankfurt"], "フライブルク": ["freiburg"],
    "ヴォルフスブルク": ["wolfsburg"], "ボルフスブルク": ["wolfsburg"],
    "ブレーメン": ["werder bremen", "bremen"], "Wブレーメン": ["werder bremen", "bremen"],
    "メンヘングラートバッハ": ["monchengladbach", "gladbach"], "グラードバッハ": ["monchengladbach", "gladbach"],
    "Mグラードバッハ": ["monchengladbach", "gladbach"], "ボルシアMG": ["monchengladbach", "gladbach"],
    "ウニオン": ["union berlin"], "マインツ": ["mainz"], "アウクスブルク": ["augsburg"],
    "ホッフェンハイム": ["hoffenheim"], "ハイデンハイム": ["heidenheim"], "ボーフム": ["bochum"],
    "ザンクトパウリ": ["st. pauli", "st pauli"], "キール": ["holstein kiel", "kiel"],
    "ハンブルガー": ["hamburger sv", "hamburg"], "ケルン": ["fc koln", "cologne"],
    # ラ・リーガ / セリエA / リーグアン / 欧州カップ
    "レアルマドリード": ["real madrid"], "レアルマドリー": ["real madrid"], "Rマドリード": ["real madrid"],
    "バルセロナ": ["barcelona"], "アトレティコ": ["atletico madrid"], "Aマドリー": ["atletico madrid"], "Aマドリード": ["atletico madrid"],
    "ビルバオ": ["athletic club", "athletic bilbao"], "Aビルバオ": ["athletic club", "athletic bilbao"],
    "ソシエダ": ["real sociedad"], "Rソシエダ": ["real sociedad"], "ビジャレアル": ["villarreal"],
    "ベティス": ["real betis"], "セビージャ": ["sevilla"], "バレンシア": ["valencia"],
    "ジローナ": ["girona"], "セルタ": ["celta vigo", "celta"],
    "インテル": ["inter milan", "internazionale"], "ACミラン": ["ac milan"], "ミラン": ["ac milan"],
    "ユヴェントス": ["juventus"], "ユベントス": ["juventus"], "ナポリ": ["napoli"],
    "アタランタ": ["atalanta"], "ローマ": ["as roma"], "ラツィオ": ["lazio"],
    "フィオレンティーナ": ["fiorentina"], "ボローニャ": ["bologna"], "トリノ": ["torino"],
    "パリサンジェルマン": ["paris saint", "psg"], "パリSG": ["paris saint", "psg"], "PSG": ["paris saint", "psg"],
    "モナコ": ["as monaco", "monaco"], "マルセイユ": ["marseille"], "リール": ["lille"],
    "リヨン": ["lyon"], "ニース": ["ogc nice", "nice"], "ランス": ["rc lens", "lens"], "ブレスト": ["brest"],
    "PSV": ["psv eindhoven", "psv"], "アイントホーフェン": ["psv eindhoven", "psv"],
    "フェイエノールト": ["feyenoord"], "アヤックス": ["ajax"], "AZ": ["az alkmaar"],
    "ポルト": ["fc porto", "porto"], "ベンフィカ": ["benfica"], "スポルティング": ["sporting cp", "sporting lisbon"],
    "セルティック": ["celtic"], "レンジャーズ": ["glasgow rangers", "rangers"],
    "クラブブルッヘ": ["club brugge"], "ブルッヘ": ["club brugge"], "ブルージュ": ["club brugge"],
    "スラヴィア": ["slavia prague"], "スラビア": ["slavia prague"], "スパルタプラハ": ["sparta prague"],
    "シャフタール": ["shakhtar"], "ザルツブルク": ["salzburg"], "シュトゥルム": ["sturm graz"],
    "ガラタサライ": ["galatasaray"], "フェネルバフチェ": ["fenerbahce"], "オリンピアコス": ["olympiacos"],
    "ディナモザグレブ": ["dinamo zagreb"], "ツルヴェナ": ["crvena zvezda", "red star"],
    "ヤングボーイズ": ["young boys"], "ボデ": ["bodo/glimt", "bodo"], "コペンハーゲン": ["copenhagen"],
}

ESPN_EXCLUDE_PAIRS = {
    "レンジャーズ": ["queens park"],
    "インテル": ["miami"],
    "ミラン": ["inter milan"],
    "ACミラン": ["inter milan"],
    "FC東京": ["verdy"],
    "横浜FM": ["yokohama fc"],
}

ESPN_OVERSEAS_LEAGUES = [
    "uefa.champions", "uefa.europa", "uefa.europa.conf",
    "eng.1", "ger.1", "ger.2", "esp.1", "ita.1", "fra.1", "ned.1", "por.1"
]

INVALID_TEAM_EXACT = {
    "開催日", "試合日", "競技場", "スタジアム", "指定試合", "ホーム", "アウェイ",
    "対戦カード", "投票率", "販売終了", "締切", "結果", "くじ", "払戻", "合計",
    "未発表", "中止", "延期", "一覧", "スケジュール", "購入", "ネット決済", "データ",
    "vs", "VS", "Vs", "対", "試合", "No", "NO", "枠", "チーム", "対戦"
}

STADIUM_ONLY_HINTS = (
    "スタジアム", "競技場", "ドーム", "アリーナ", "パーク", "グラウンド", "球技場", "陸上",
    "埼玉", "日産ス", "味スタ", "豊田ス", "ノエスタ", "パナスタ", "ヨドコウ", "デンカ",
    "エディオン", "Eピース", "ベススタ", "ニッパツ", "レモンS", "三協F柏", "カシマ",
    "サンガS", "ユアスタ", "プレド", "ヤマハ", "アイスタ", "JFEス", "フクアリ", "NACK",
    "Gスタ", "U等々力", "等々力", "ピースタ", "駅スタ", "クラド", "ソユスタ", "NDスタ"
)

VERIFIED_ROUND_RESULTS = {
    "1672": {
        "1": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "2": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "3": {"hs": 3, "as": 2, "res": "1", "status": "final", "source": "verified"},
        "4": {"hs": 5, "as": 4, "res": "1", "status": "final", "source": "verified"},
        "5": {"hs": 1, "as": 3, "res": "2", "status": "final", "source": "verified"},
        "6": {"hs": 1, "as": 6, "res": "2", "status": "final", "source": "verified"},
        "7": {"hs": 1, "as": 2, "res": "2", "status": "final", "source": "verified"},
        "8": {"hs": 4, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "9": {"hs": 0, "as": 2, "res": "2", "status": "final", "source": "verified"},
        "10": {"hs": 2, "as": 3, "res": "2", "status": "final", "source": "verified"},
        "11": {"hs": 2, "as": 2, "res": "0", "status": "final", "source": "verified"},
        "12": {"hs": 1, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "13": {"hs": 2, "as": 1, "res": "1", "status": "final", "source": "verified"}
    },
    "1676": {
        "1": {"hs": 3, "as": 2, "res": "1", "status": "final", "source": "verified"},
        "2": {"hs": 0, "as": 0, "res": "0", "status": "final", "source": "verified"},
        "3": {"hs": 1, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "4": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "5": {"hs": 2, "as": 2, "res": "0", "status": "final", "source": "verified"},
        "6": {"hs": 0, "as": 1, "res": "2", "status": "final", "source": "verified"},
        "7": {"hs": 0, "as": 0, "res": "0", "status": "final", "source": "verified"},
        "8": {"hs": 1, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "9": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "10": {"hs": 0, "as": 1, "res": "2", "status": "final", "source": "verified"},
        "11": {"hs": 1, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "12": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "13": {"hs": 3, "as": 1, "res": "1", "status": "final", "source": "verified"}
    },
    "1677": {
        "1": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "2": {"hs": 3, "as": 2, "res": "1", "status": "final", "source": "verified"},
        "3": {"hs": 1, "as": 2, "res": "2", "status": "final", "source": "verified"},
        "4": {"hs": 2, "as": 0, "res": "1", "status": "final", "source": "verified"},
        "5": {"hs": 3, "as": 0, "res": "1", "status": "final", "source": "verified"}
    },
    "1678": {
        "1": {"hs": 3, "as": 5, "res": "2", "status": "final", "source": "verified"},
        "2": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "3": {"hs": 1, "as": 2, "res": "2", "status": "final", "source": "verified"},
        "4": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "5": {"hs": 0, "as": 1, "res": "2", "status": "final", "source": "verified"},
        "6": {"hs": 3, "as": 2, "res": "1", "status": "final", "source": "verified"},
        "7": {"hs": 2, "as": 1, "res": "1", "status": "final", "source": "verified"},
        "8": {"hs": 2, "as": 4, "res": "2", "status": "final", "source": "verified"},
        "9": {"hs": 2, "as": 1, "res": "1", "status": "final", "source": "verified"},
        "10": {"hs": 1, "as": 1, "res": "0", "status": "final", "source": "verified"},
        "11": {"hs": 0, "as": 0, "res": "0", "status": "final", "source": "verified"},
        "12": {"hs": 0, "as": 0, "res": "0", "status": "final", "source": "verified"},
        "13": {"hs": 2, "as": 1, "res": "1", "status": "final", "source": "verified"}
    }
}


def load_existing_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8-sig") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    if not isinstance(d.get("rounds"), dict):
                        d["rounds"] = {}
                    if not isinstance(d.get("model_params"), dict):
                        d["model_params"] = {"home_adv": DEFAULT_HOME_ADV}
                    if not isinstance(d.get("match_history_cache"), list):
                        d["match_history_cache"] = []
                    return d
        except Exception:
            pass
    return {"rounds": {}, "model_params": {"home_adv": DEFAULT_HOME_ADV}, "match_history_cache": []}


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
                if el in ("utf-8", "utf8"):
                    return "utf-8-sig"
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
            for base_enc in ["utf-8-sig", "cp932", "shift_jis", "euc-jp"]:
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
    known = sum(1 for g in official_games if is_known_jleague_team(g[4], stats) or is_known_jleague_team(g[5], stats))
    return known < len(official_games) / 2.0


def is_stadium_cell(txt):
    t = unicodedata.normalize("NFKC", txt or "").strip()
    if not t:
        return False
    if is_known_jleague_team(norm_team(t)) and not any(t.endswith(s) for s in ("ス", "ド", "S", "スタ", "ドーム", "スタジアム", "競技場", "球技場", "陸上")):
        return False
    return any(h in t for h in STADIUM_ONLY_HINTS)


def mask_stadium_phrases(text):
    """「柏市スタジアム」「新潟市陸上競技場」等の会場表記をマスクし、地名による誤チーム抽出を完全防止"""
    nfkc = unicodedata.normalize("NFKC", text or "")
    # 会場名・自治体名＋施設名の連続句を除去
    nfkc = re.sub(r"[^\s　]{1,14}(?:スタジアム|競技場|球技場|ドーム|アリーナ|パーク|グラウンド|陸上競技場|陸上|運動公園)[^\s　]{0,6}", " ", nfkc)
    nfkc = re.sub(r"[^\s　]{1,8}[都道府県市区町村](?:立|営)?[^\s　]{0,10}", " ", nfkc)
    return nfkc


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
    cleaned = mask_stadium_phrases(text)
    patterns = list(TEAM_ALIAS_MAP.items()) + [(v, v) for v in STADIUM_COORDS.keys()]
    if stats:
        patterns += [(v, v) for v in stats.keys()]
    patterns.sort(key=lambda x: len(x[0]), reverse=True)
    masked, found = cleaned, []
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
    cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
    for i, c in enumerate(cells):
        cs = c.strip()
        if re.fullmatch(r"(?:vs|VS|Vs|V\.S\.|対|[-－ー])", cs) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a and not is_stadium_cell(cells[i - 1]):
                return [h, a]
    for c in cells:
        parts = re.split(r"\s*(?:vs|VS|Vs|V\.S\.|対)\s*", c.strip())
        if len(parts) == 2:
            h, a = norm_team(parts[0]), norm_team(parts[1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    for i, c in enumerate(cells):
        cs = c.strip()
        is_date_cell = bool(re.fullmatch(r"(?:0\d|1[0-2])-(?:0\d|[12]\d|3[01])", cs))
        is_score_cell = (not is_date_cell) and bool(re.match(r"^([0-9]|1[0-5])\s*[-－ー]\s*([0-9]|1[0-5])(?:\s*[\(（].*[\)）])?$", cs))
        if (is_score_cell or "引き分け" in cs) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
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
    non_stad = [c for c in cells if not is_stadium_cell(c)]
    return extract_two_teams_in_order(" ".join(non_stad), stats)


def validate_games(games, expected_counts=(13, 10, 5)):
    """ガード①: 枠番号の完全連続性・チーム名妥当性・同一回内のチーム重複ゼロを検証（miniA+B 10試合対応）"""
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
    - 枠番号列を自動特定し、「第14節」列によるBIG誤破棄バグを解消（実際に1〜14の連続枠を持つBIG表のみ除外）
    - rowspan結合された開催日を直前行から正確に引き継ぐ
    """
    wds = ["月", "火", "水", "木", "金", "土", "日"]
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    raw_rows = []
    last_match_d = None

    for tr in direct_trs:
        cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
        row_txt = " ".join(c for c in cells if c)
        if len(row_txt) < 6 or len(row_txt) > 360:
            continue
        m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", row_txt)
        if m_md:
            try:
                last_match_d = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), today)
            except Exception:
                pass
        teams = extract_two_teams_from_tr(tr, stats)
        if len(teams) != 2:
            continue
        cand_nums = []
        for idx_c, c in enumerate(cells[:6]):
            m = re.fullmatch(r"(?:第)?0?([1-9]|1[0-4])(?:枠|\.)?", c.strip())
            if m:
                cand_nums.append((idx_c, int(m.group(1))))
        if not cand_nums:
            continue
        raw_rows.append((cand_nums, last_match_d or today, row_txt, teams))

    if not raw_rows:
        return []

    # 列位置ごとに1から始まる連続整数列を評価し、真の「枠番号列」を特定（節番号14の誤認を完全防止）
    col_vals = {}
    for cand_nums, _, _, _ in raw_rows:
        for col_i, val in cand_nums:
            col_vals.setdefault(col_i, []).append(val)

    best_col = None
    best_score = -1
    for col_i, vals in col_vals.items():
        uniq = sorted(set(vals))
        # BIG(14試合)テーブル判定: 同一列に1〜14の連続枠番号が揃っていれば即除外
        if len(uniq) == 14 and uniq == list(range(1, 15)):
            return []
        seq_len = 0
        while (seq_len + 1) in uniq:
            seq_len += 1
        if seq_len > best_score:
            best_score = seq_len
            best_col = col_i

    frame_map = {}
    for cand_nums, match_d, row_txt, teams in raw_rows:
        f_idx = None
        if best_col is not None:
            for col_i, val in cand_nums:
                if col_i == best_col and 1 <= val <= max_frame:
                    f_idx = val
                    break
        if f_idx is None:
            for _, val in cand_nums:
                if 1 <= val <= max_frame and val not in frame_map:
                    f_idx = val
                    break
        if f_idx is None or f_idx in frame_map:
            continue
        m_ko = re.search(r"\b((?:[01]?\d|2[0-3]):[0-5]\d)\b", row_txt)
        ko_str = m_ko.group(1).zfill(5) if m_ko else ""
        d_str = "{}月{}日({}) {}".format(match_d.month, match_d.day, wds[match_d.weekday()], ko_str or "時刻未定")
        frame_map[f_idx] = (f_idx, match_d, match_d.strftime("%Y-%m-%d"), d_str, teams[0], teams[1], ko_str)

    # 1〜14枠が揃ったBIGテーブルを最終ガード
    if len(frame_map) >= 14:
        return []
    return [frame_map[k] for k in sorted(frame_map.keys())]


def extract_deadline_from_text(text):
    nfkc = unicodedata.normalize("NFKC", text or "")
    date_pat = r"(\d{4})[年/](\d{1,2})[月/](\d{1,2})日?(?:\(([月火水木金土日])\))?"
    patterns = [
        r"販売終了日?[^\d]{0,12}" + date_pat + r"[^\d]{0,60}ネット決済\)?\s*(\d{1,2}:\d{2})",
        r"販売終了日?[^\d]{0,12}" + date_pat + r".{0,45}?ネット決済\)?\s*(\d{1,2}:\d{2})",
        r"(?:販売終了|販売締切|締切日時|ネット決済)[^\d]{0,18}" + date_pat + r"\s*(\d{1,2}:\d{2})",
        r"販売期間[^\d]{0,12}" + date_pat + r"\s*\d{1,2}:\d{2}\s*[〜~～\-－ー]\s*" + date_pat + r"\s*(\d{1,2}:\d{2})",
    ]
    for idx_p, pat in enumerate(patterns):
        m = re.search(pat, nfkc)
        if m:
            if idx_p == 3:
                y, mo, d, wd, hm = int(m.group(5)), int(m.group(6)), int(m.group(7)), m.group(8), m.group(9)
            else:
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
    """ガード②: 公式くじ情報から toto / miniA / miniB / goal3 を全抽出"""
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
                    sections.setdefault(cur_rid, {"toto": [], "miniA": [], "miniB": [], "goal3": [], "deadline": ""})
            elif cur_rid and cur_lot != "ignore" and cur_rid in sections:
                dl = extract_deadline_from_text(txt)
                if dl and (not sections[cur_rid]["deadline"] or cur_lot in ("toto", "miniA", "miniB")):
                    sections[cur_rid]["deadline"] = dl
        else:
            i_rid, i_lot = detect_table_internal_heading(el, lot_strict, lot_loose)
            if i_rid:
                cur_rid, cur_lot = i_rid, i_lot
                if cur_lot != "ignore":
                    sections.setdefault(cur_rid, {"toto": [], "miniA": [], "miniB": [], "goal3": [], "deadline": ""})

            if not cur_rid or cur_lot == "ignore" or cur_rid not in sections:
                continue
            direct_trs = [tr for tr in el.find_all("tr") if tr.find_parent("table") == el]
            if not direct_trs:
                continue
            direct_txt = " ".join(unicodedata.normalize("NFKC", tr.get_text(" ", strip=True)) for tr in direct_trs)
            dl = extract_deadline_from_text(direct_txt)
            if dl and (not sections[cur_rid]["deadline"] or cur_lot in ("toto", "miniA", "miniB")):
                sections[cur_rid]["deadline"] = dl

            if cur_lot == "toto" and not sections[cur_rid]["toto"]:
                g = parse_direct_table_rows(el, stats, today, 13)
                if validate_games(g, (13,)):
                    sections[cur_rid]["toto"] = g
            elif cur_lot == "miniA" and not sections[cur_rid]["miniA"]:
                g = parse_direct_table_rows(el, stats, today, 5)
                if validate_games(g, (5,)):
                    sections[cur_rid]["miniA"] = g
            elif cur_lot == "miniB" and not sections[cur_rid]["miniB"]:
                g = parse_direct_table_rows(el, stats, today, 5)
                if validate_games(g, (5,)):
                    sections[cur_rid]["miniB"] = g
            elif cur_lot == "goal3" and not sections[cur_rid]["goal3"]:
                g = parse_direct_table_rows(el, stats, today, 3)
                if validate_games(g, (3,)):
                    sections[cur_rid]["goal3"] = g
    return sections


def combine_mini_a_b(mini_a, mini_b):
    """mini toto A組(5試合)＋B組(5試合)が両方存在する場合、10試合構成（第1〜5枠:A組 / 第6〜10枠:B組）へ統合"""
    if validate_games(mini_a, (5,)) and validate_games(mini_b, (5,)):
        a_keys = {(canonical_team_key(g[4]), canonical_team_key(g[5])) for g in mini_a}
        b_keys = {(canonical_team_key(g[4]), canonical_team_key(g[5])) for g in mini_b}
        if not (a_keys & b_keys):
            shifted_b = [(g[0] + 5, g[1], g[2], g[3], g[4], g[5], g[6]) for g in mini_b]
            merged = list(mini_a) + shifted_b
            if validate_games(merged, (10,)):
                return merged
    if validate_games(mini_a, (5,)):
        return list(mini_a)
    if validate_games(mini_b, (5,)):
        return list(mini_b)
    return []


def verify_page_round_id(soup, expected_rid):
    """ガード③: <a>リンク（別回へのナビ・サイドバー）を除外した本文で要求回号を厳格検証"""
    if not expected_rid:
        return True
    hdrs = " ".join(unicodedata.normalize("NFKC", t.get_text(" ", strip=True)) for t in soup.find_all(["title", "h1", "h2", "h3", "caption"]))
    found = re.findall(r"第\s*(\d{4})\s*回", hdrs)
    if found:
        return expected_rid in found
    # 非リンク要素のテキストのみ走査（サイドバーリンクによる誤通過を防止）
    non_link_chunks = []
    for el in soup.find_all(["p", "div", "th", "td", "span", "strong"]):
        if el.find("a") is not None:
            continue
        t = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
        if t and len(t) <= 160 and "第" in t and "回" in t:
            non_link_chunks.append(t)
    found_b = re.findall(r"第\s*(\d{4})\s*回", " ".join(non_link_chunks))
    return expected_rid in found_b


def parse_rakuten_schedule_page(html, expected_rid, stats, today):
    """楽天totoスケジュールページから本戦(13)/miniA(5)/miniB(5)とGOAL3を抽出"""
    if not html:
        return "", [], []
    soup = BeautifulSoup(html, "html.parser")
    if not verify_page_round_id(soup, expected_rid):
        return "", [], []
    dl = extract_deadline_from_text(soup.get_text(" ", strip=True))
    best_toto, best_mA, best_mB, best_g3 = [], [], [], []
    cur_lot = ""
    lot_hdr_re = re.compile(r"(?:第\s*\d{4}\s*回\s*)?(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto\s*GOAL2|MEGA\s*BIG|100円BIG|mini\s*BIG|BIG1000|BIG|toto)", re.IGNORECASE)

    def _update_lot(txt):
        m_lot = lot_hdr_re.search(txt)
        if not m_lot:
            return None
        compact = re.sub(r"\s+", "", m_lot.group(1)).lower()
        if "goal2" in compact or "big" in compact:
            return "ignore"
        if "goal3" in compact:
            return "goal3"
        if "a組" in compact:
            return "miniA"
        if "b組" in compact:
            return "miniB"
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
            elif cur_lot == "miniB":
                if validate_games(g, (5,)) and not best_mB:
                    best_mB = g
            elif cur_lot == "miniA":
                if validate_games(g, (5,)) and not best_mA:
                    best_mA = g
            else:
                if validate_games(g, (13,)) and not best_toto:
                    best_toto = g
                elif validate_games(g, (5,)) and not best_mA:
                    best_mA = g
                elif validate_games(g, (3,)) and not best_g3:
                    best_g3 = g

    best_main = best_toto or combine_mini_a_b(best_mA, best_mB)
    return dl, best_main, best_g3


def map_goal3_frames(official_games, goal3_games):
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


def is_result_entry_final(entry, match_date_iso="", today=None, require_official=False):
    """
    結果レコードが確定済か判定する。
    require_official=True の場合、公式toto結果/検証済み結果(source in official/verified)のみを確定とみなし、
    カップ戦延長(AET)等の速報API結果による公式結果ロックアウトを防止する。
    """
    if not isinstance(entry, dict):
        return False
    st = str(entry.get("status") or "").lower()
    src = str(entry.get("source") or "").lower()
    if st in ("live", "ht"):
        return False
    if entry.get("hs") in ("-", "", None):
        return False
    if require_official:
        if src in ("official", "verified"):
            return st in ("final", "cancelled", "")
        if match_date_iso and today:
            try:
                md = datetime.date.fromisoformat(str(match_date_iso)[:10])
                if md <= today - datetime.timedelta(days=7):
                    return st in ("final", "cancelled", "")
            except Exception:
                pass
        return False
    if st in ("final", "cancelled"):
        return True
    if match_date_iso and today:
        try:
            md = datetime.date.fromisoformat(str(match_date_iso)[:10])
            return md <= today - datetime.timedelta(days=2)
        except Exception:
            pass
    return True


def _result_progress_rank(entry):
    """速報・確定レコードの進行度スコア（巻き戻り上書きを防止）"""
    if not isinstance(entry, dict):
        return (-1, -1, -1, -1)
    src = str(entry.get("source") or "").lower()
    st = str(entry.get("status") or "").lower()
    clk = str(entry.get("clock") or "")
    src_prio = 3 if src in ("official", "verified") else (2 if src in ("live_jleague", "live_sportsnavi") else 1)
    if st in ("final", "cancelled"):
        st_rank = 400
    elif st == "ht" or "HT" in clk.upper():
        st_rank = 200
    elif st == "live":
        m_min = re.search(r"(\d{1,3})", clk)
        mins = int(m_min.group(1)) if m_min else 0
        if "後半" in clk and mins < 45:
            mins += 45
        elif "延長" in clk:
            mins += 90
        st_rank = 100 + min(130, mins)
    else:
        st_rank = 0
    try:
        tot_g = int(entry.get("hs")) + int(entry.get("as"))
    except Exception:
        tot_g = -1
    return (1 if src_prio == 3 else 0, st_rank, tot_g, src_prio)


def should_replace_result(cur, cand):
    """既存結果(cur)を候補結果(cand)で更新すべきか判定（公式保護＋進行度巻き戻り防止）"""
    if not isinstance(cand, dict):
        return False
    if not isinstance(cur, dict):
        return True
    cur_src = str(cur.get("source") or "").lower()
    cand_src = str(cand.get("source") or "").lower()
    if cur_src in ("official", "verified") and cur.get("hs") not in ("-", "", None):
        return cand_src in ("official", "verified") and _result_progress_rank(cand) > _result_progress_rank(cur)
    if cand_src in ("official", "verified"):
        return True
    cur_r = _result_progress_rank(cur)
    cand_r = _result_progress_rank(cand)
    if cand_r[1] < cur_r[1] and cand_r[2] <= cur_r[2]:
        return False
    return True


def fetch_all_official_rounds(stats, today, existing_rounds=None):
    """発表済みの全開催回を網羅取得＋異常回号フィルタ＋miniB(10試合)対応＋多重検証"""
    anchor_rids = set()
    for rk in (existing_rounds or {}).keys():
        m = re.search(r"第(\d{4})回", rk)
        if m:
            anchor_rids.add(int(m.group(1)))

    combined = {}
    ov_html = fetch_url("https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form", 12)
    for rid_s, s_val in parse_official_lot_info_sections(ov_html, stats, today).items():
        rv_i = int(rid_s)
        if 1500 <= rv_i <= 2500:
            anchor_rids.add(rv_i)
            combined[rid_s] = s_val

    rids = set(anchor_rids)
    for u in [
        "https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001InittotoSerLotSchedule.form",
        "https://toto.rakuten.co.jp/toto/",
        "https://toto.rakuten.co.jp/toto/schedule/",
        "https://toto.rakuten.co.jp/minitoto/",
    ]:
        h = fetch_url(u, 12)
        if h:
            for m in re.findall(r"第\s*(\d{4})\s*回", unicodedata.normalize("NFKC", BeautifulSoup(h, "html.parser").get_text(" ", strip=True))):
                v_i = int(m)
                if 1500 <= v_i <= 2500:
                    rids.add(v_i)

    if not rids:
        return []
    # 異常4桁表記（例: 第2000回記念等）によるmax_id暴走を防ぐ中央値ガード
    ref_pool = sorted(anchor_rids) if anchor_rids else sorted(rids)
    anchor_med = int(statistics.median(ref_pool))
    valid_rids = {x for x in rids if abs(x - anchor_med) <= 35}
    if not valid_rids:
        valid_rids = set(ref_pool)
    max_id = max(valid_rids)
    scan_min = max(1600, max_id - 10)
    valid_rids.update(range(scan_min, max_id + 6))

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
            and is_result_entry_final(acts.get(str(m.get("f"))), m.get("match_date", ""), today, require_official=True)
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

    for rid in [str(x) for x in sorted(valid_rids) if x >= scan_min]:
        if rid in completed_existing_rids:
            continue
        sec = combined.get(rid)
        if not sec or (not sec.get("toto") and not sec.get("miniA") and not sec.get("miniB")):
            h_ind = fetch_url("https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form?holdCntId={}".format(rid), 12)
            sec = parse_official_lot_info_sections(h_ind, stats, today).get(rid)

        primary = []
        if sec:
            primary = sec.get("toto") or combine_mini_a_b(sec.get("miniA", []), sec.get("miniB", []))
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
                elif primary and len(primary) == 5 and len(r_games) in (10, 13):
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

        if not validate_games(primary, (13, 10, 5)):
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


def _fetch_vote_rates_for_cid(rid, cid, target_cnt, is_overseas=False):
    best_votes = {}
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


def get_official_vote_rates(rid, is_overseas=False, game_count=13):
    """公式投票率取得（toto本戦13試合:01 / miniA+B 10試合:06+07 / miniA単独5試合:06 完全対応）"""
    if not rid:
        return {}
    if game_count == 10:
        v_a = _fetch_vote_rates_for_cid(rid, "06", 5, is_overseas)
        v_b = _fetch_vote_rates_for_cid(rid, "07", 5, is_overseas)
        merged = dict(v_a)
        for k, val in v_b.items():
            merged[k + 5] = val
        return merged
    if game_count == 5:
        return _fetch_vote_rates_for_cid(rid, "06", 5, is_overseas)
    return _fetch_vote_rates_for_cid(rid, "01", 13, is_overseas)


def calc_travel_penalty(h_team, a_team):
    c1, c2 = STADIUM_COORDS.get(h_team), STADIUM_COORDS.get(a_team)
    if not c1 or not c2:
        return 1.0, ""
    lat1, lon1, lat2, lon2 = map(math.radians, [c1[0], c1[1], c2[0], c2[1]])
    val = min(1.0, math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    km = int(12742.0 * math.asin(math.sqrt(max(0.0, val))))
    return (0.975, "遠征{}km".format(km)) if km >= 800 else ((0.985, "遠征{}km".format(km)) if km >= 500 else (1.0, ""))


def iter_minimal_match_blocks(soup, max_len=260):
    """ネストされた親<div>による別試合混入を防ぐため、最小単位の試合カード要素のみを列挙する"""
    for blk in soup.find_all(["tr", "li", "div", "section", "a"]):
        if blk.name == "tr" and blk.find("table") is not None:
            continue
        txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
        if not (6 <= len(txt) <= max_len):
            continue
        # 親コンテナが複数試合の日付や時刻を含む場合はスキップ
        if len(re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", txt)) >= 2:
            continue
        yield blk, txt


def fetch_recent_match_dates(official_games, stats):
    """
    各チームの当該試合日より厳密に前の最新試合日を取得する。
    - 土日2日間開催での土曜試合自己上書きバグを根本修正
    - ACLE / ACL2 / 天皇杯 / ルヴァン杯を網羅
    """
    if not official_games or is_overseas_round_games(official_games, stats):
        return {}
    team_match_date = {}
    for g in official_games:
        for tm in (g[4], g[5]):
            if tm not in team_match_date or g[1] < team_match_date[tm]:
                team_match_date[tm] = g[1]

    dates = [g[1] for g in official_games]
    min_d = (min(dates) - datetime.timedelta(days=8)).strftime("%Y-%m-%d")
    max_d = (max(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    last_played = {}
    for div in ["j1", "j2", "j3", "leaguecup", "acle", "acl2", "emperorscup"]:
        html = fetch_url("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d), 9)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for _blk, txt in iter_minimal_match_blocks(soup, 240):
            m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", txt)
            if not m_md:
                continue
            try:
                p_date = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), min(dates))
            except Exception:
                continue
            for tm in extract_two_teams_in_order(txt, stats):
                target_d = team_match_date.get(tm)
                if not target_d:
                    continue
                # 厳密に当該試合日より前（1〜8日前）の試合だけを記録（土日跨ぎでの自己上書きを完全防止）
                if target_d - datetime.timedelta(days=8) <= p_date < target_d:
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
        soup = BeautifulSoup(html, "html.parser")
        for blk, txt in iter_minimal_match_blocks(soup, 280):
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


def extract_live_or_final_score_from_text(row_txt, hn="", an="", source_tag="live_jleague"):
    """Jリーグ公式(/game/, search-list)・スポーツナビ速報行から試合中(live/ht)・確定(final/cancelled)スコアを抽出"""
    norm_txt = unicodedata.normalize("NFKC", row_txt or "")
    if any(kw in norm_txt for kw in ("試合中止", "開催中止", "不成立")):
        return {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止", "source": source_tag}

    # 延長戦・PK戦決着はtoto90分ルール違反防止のため暫定(live)扱いに留める
    is_extra_time = bool(re.search(r"延長|AET|PK戦|PK\s*\d", norm_txt, re.IGNORECASE))
    status = None
    clock = ""
    if "試合終了" in norm_txt or re.search(r"(?<![販売受付配信申込公開])終了", norm_txt):
        if is_extra_time:
            status, clock = "live", "延長終了(公式90分待)"
        else:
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

    cleaned = re.sub(r"[\(（](?:前半|後半|PK)[^\)）]{0,16}[\)）]", " ", norm_txt)
    cleaned = re.sub(r"\b[Jj][1-3]\b|\bU-?\d{2}\b|\d{4}[年/-]\d{1,2}[月/-]\d{1,2}日?|\d{1,2}[月/]\d{1,2}日?|第\s*\d{1,2}\s*節|\b(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b|\b[012]?\d:[0-5]\d(?:\s*KO)?\b|\d+(?:\.\d+)?\s*[%％]", " ", cleaned)
    cleaned = re.sub(r"^(?:第\s*)?0?(?:[1-9]|1[0-3])(?:\s*枠)?\b", " ", cleaned.strip())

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
                "status": status, "clock": clock, "source": source_tag
            }

    no_clock = re.sub(clock_pat, " ", cleaned)
    if hn and an:
        m_sp = re.search(r"(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])\s+\S+\s+(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])", no_clock)
        if m_sp:
            hs, as_ = int(m_sp.group(1)), int(m_sp.group(2))
            return {
                "hs": hs, "as": as_,
                "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
                "status": status, "clock": clock, "source": source_tag
            }
    nums = [int(x) for x in re.findall(r"(?<![A-Za-z\d.])([0-9]|1[0-5])(?![A-Za-z\d.])", no_clock)]
    if len(nums) == 2:
        hs, as_ = nums[0], nums[1]
        return {
            "hs": hs, "as": as_,
            "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
            "status": status, "clock": clock, "source": source_tag
        }
    return None


def match_jp_to_espn_name(jp_name, espn_name):
    """日本語チーム名とESPN英語チーム名の厳密照合（別チーム誤爆防止＋海外略称完全対応）"""
    en = (espn_name or "").lower()
    if not en or not jp_name:
        return False
    norm_jp = norm_team(jp_name)
    key_jp = canonical_team_key(jp_name)

    # 1) 辞書完全/部分一致（長キー優先＋除外語チェック）
    for k in sorted(TEAM_EN_TOKENS.keys(), key=len, reverse=True):
        kk = canonical_team_key(k)
        if norm_jp == k or key_jp == kk or (len(kk) >= 3 and (kk in key_jp or key_jp in kk)):
            excl = ESPN_EXCLUDE_PAIRS.get(k, [])
            if any(ex in en for ex in excl):
                return False
            if any(t in en for t in TEAM_EN_TOKENS[k]):
                return True
            # 完全一致キーが英語名と不一致なら他キーへの誤爆を防ぐ
            if norm_jp == k or key_jp == kk:
                return False
    # 2) ASCII英字フォールバック
    ascii_toks = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", unicodedata.normalize("NFKC", jp_name)) if w.lower() not in ("fc", "sc", "ac", "cf", "sv", "rb", "afc")]
    if ascii_toks and all(t in en for t in ascii_toks):
        return True
    return False


def parse_iso_event_date_jst(iso_str):
    """ESPN ISO8601 UTC日時("2026-12-12T19:30Z")をJST日付へ変換"""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", str(iso_str or ""))
    if not m:
        return None
    try:
        dt_utc = datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), tzinfo=datetime.timezone.utc)
        return dt_utc.astimezone(datetime.timezone(datetime.timedelta(hours=9))).date()
    except Exception:
        return None


def fetch_espn_live_scores(official_games, is_overseas, now_jst, actuals):
    """
    ESPN公開スコアボードAPIからリアルタイム速報（live / ht / final）を補完取得。
    - イベント日時をJST換算し、対象枠match_dateと±1日以内の試合のみ採用（別日・別大会混入防止）
    - AET/Pens延長決着は暫定(live)扱いにしてtoto公式90分結果をロックアウトしない
    """
    pending = [
        g for g in official_games
        if not is_result_entry_final(actuals.get(str(g[0])), g[2], now_jst.date(), require_official=False)
        and g[1] <= now_jst.date() + datetime.timedelta(days=1)
    ]
    if not pending:
        return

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
            ev_date_jst = parse_iso_event_date_jst(ev.get("date"))
            comps = ev.get("competitions") or []
            if not comps:
                continue
            comp = comps[0]
            st_type = (comp.get("status") or {}).get("type") or {}
            state = str(st_type.get("state") or "").lower()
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
                if ev_date_jst is not None and abs((ev_date_jst - g[1]).days) > 1:
                    continue
                if match_jp_to_espn_name(g[4], h_en) and match_jp_to_espn_name(g[5], a_en):
                    try:
                        hs = int(home_c.get("score"))
                        as_ = int(away_c.get("score"))
                    except Exception:
                        continue
                    det_lo = detail.lower()
                    if "cancel" in det_lo or "postpon" in det_lo:
                        cand_e = {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止", "source": "live_espn"}
                    else:
                        is_et_pen = ("aet" in det_lo) or ("pen" in det_lo) or ("extra" in det_lo)
                        if is_et_pen:
                            st_val, clk = "live", "延長/PK(公式90分待)"
                        elif completed or state == "post":
                            st_val, clk = "final", "試合終了"
                        elif "HT" in detail.upper() or "HALF" in detail.upper():
                            st_val, clk = "ht", "HT"
                        else:
                            st_val, clk = "live", (detail or "試合中")
                        cand_e = {
                            "hs": hs, "as": as_,
                            "res": "1" if hs > as_ else ("0" if hs == as_ else "2"),
                            "status": st_val, "clock": clk, "source": "live_espn"
                        }
                    if should_replace_result(actuals.get(str(g[0])), cand_e):
                        actuals[str(g[0])] = cand_e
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
    """公式結果テーブルのセル単位パース（末尾備考列・第14節誤認・中止特例に対応）"""
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    exp_map = {g[0]: (g[4], g[5]) for g in (expected_games or [])}
    found = {}
    team_hits = 0
    seen_14_seq = set()

    for tr in direct_trs:
        cells = [cell_text_with_img_alt(c) for c in tr.find_all(["td", "th"])]
        if len(cells) < 4:
            continue

        f_idx = None
        for c in cells[:5]:
            m_f = re.fullmatch(r"(?:第)?0?([1-9]|1[0-4])(?:枠|\.)?", c.strip())
            if m_f:
                v = int(m_f.group(1))
                seen_14_seq.add(v)
                if v == 14 and len(seen_14_seq) >= 13:
                    return {}
                if 1 <= v <= expected_max_frame:
                    f_idx = v
                    break
        if f_idx is None or str(f_idx) in found:
            continue

        row_joined = " ".join(cells)
        # 末尾から最大3列を走査してくじ結果セル（1/0/2/*/中止）を検出（備考列追加にも対応）
        res_cell = None
        is_cancel_cell = False
        for rc in reversed(cells[-3:]):
            rcs = rc.strip()
            if not rcs:
                continue
            if rcs in ("*", "※", "中止", "9"):
                is_cancel_cell = True
                break
            if rcs in ("1", "0", "2"):
                res_cell = rcs
                break

        if is_cancel_cell or any(kw in row_joined for kw in ("試合中止", "開催中止", "不成立")):
            found[str(f_idx)] = {"hs": "中止", "as": "中止", "res": "*", "status": "cancelled", "clock": "中止", "source": "official"}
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

        if hs is not None and as_ is not None:
            final_res = res_cell if res_cell in ("1", "0", "2") else res_from_score
            found[str(f_idx)] = {"hs": hs, "as": as_, "res": final_res, "status": "final", "clock": "公式確定", "source": "official"}
        elif res_cell is not None and any(c.strip() in ("-", "－", "ー") for c in cells):
            found[str(f_idx)] = {"hs": "-", "as": "-", "res": res_cell, "status": "final", "clock": "公式確定", "source": "official"}
        else:
            continue

        if f_idx in exp_map and row_matches_expected_game(row_joined, exp_map[f_idx][0], exp_map[f_idx][1]):
            team_hits += 1

    if exp_map and len(found) >= 1 and team_hits < max(1, (len(found) + 1) // 2):
        return {}
    return found


def parse_official_result_page(html, rid, expected_len=13, expected_games=None):
    """公式結果ページから toto(13) / miniA(5) / miniA+B(10) の確定結果を抽出"""
    if not html:
        return {}
    soup = BeautifulSoup(html, "html.parser")
    full_txt = unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))
    if not re.search(r"第\s*{}\s*回".format(re.escape(str(rid))), full_txt):
        return {}

    cur_rid, cur_lot = "", ""
    lot_pat = r"(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto\s*GOAL2|MEGA\s*BIG|100円BIG|mini\s*BIG|BIG1000|BIG|toto)"
    lot_strict = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"\s*(?:くじ結果|結果)")
    lot_loose = re.compile(r"第\s*(\d{4})\s*回\s*" + lot_pat + r"(?:\s|$|[\(（])")
    best_by_lot = {"toto": {}, "miniA": {}, "miniB": {}}

    exp_a = [g for g in (expected_games or []) if g[0] <= 5]
    exp_b = [(g[0] - 5, g[1], g[2], g[3], g[4], g[5], g[6]) for g in (expected_games or []) if 6 <= g[0] <= 10]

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
            if cur_rid != str(rid) or cur_lot not in ("toto", "miniA", "miniB"):
                continue
            if cur_lot == "miniB":
                parsed = parse_result_table_by_cells(el, expected_max_frame=5, expected_games=exp_b)
            elif cur_lot == "miniA":
                parsed = parse_result_table_by_cells(el, expected_max_frame=5, expected_games=exp_a)
            else:
                parsed = parse_result_table_by_cells(el, expected_max_frame=13, expected_games=expected_games)
            if len(parsed) > len(best_by_lot[cur_lot]):
                best_by_lot[cur_lot] = parsed

    if expected_len == 10:
        merged = dict(best_by_lot["miniA"])
        for k, v in best_by_lot["miniB"].items():
            merged[str(int(k) + 5)] = v
        if merged:
            return merged
    elif expected_len == 5:
        if best_by_lot["miniA"]:
            return best_by_lot["miniA"]
        if best_by_lot["miniB"]:
            return best_by_lot["miniB"]
    else:
        if len(best_by_lot["toto"]) >= expected_len:
            return best_by_lot["toto"]

    if verify_page_round_id(soup, str(rid)):
        best_any = {}
        for tbl in soup.find_all("table"):
            parsed = parse_result_table_by_cells(tbl, expected_max_frame=min(13, expected_len), expected_games=expected_games)
            if len(parsed) > len(best_any):
                best_any = parsed
        if len(best_any) >= expected_len:
            return best_any

    return best_by_lot.get("toto" if expected_len == 13 else "miniA", {})


def fetch_actual_results_for_round(rid, official_games, stats, now_jst, prev_actuals=None):
    """3段階リアルタイム結果取得エンジン（公式結果最優先・延長AET保護・試合日厳格照合）"""
    actuals = dict(prev_actuals) if isinstance(prev_actuals, dict) else {}
    for k, v in VERIFIED_ROUND_RESULTS.get(str(rid), {}).items():
        if not is_result_entry_final(actuals.get(k), require_official=True):
            actuals[k] = dict(v)

    if not official_games:
        return actuals
    expected_len = len(official_games)
    all_frames = {str(g[0]) for g in official_games}
    date_map = {str(g[0]): g[2] for g in official_games}

    # 全枠が「公式確定済」なら通信不要（速報API由来のfinalは公式確定するまで必ず公式ページを再確認！）
    if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date(), require_official=True) for f in all_frames):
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

        # 1) toto公式・楽天totoの確定結果（最優先：source="official"で上書き確定）
        official_result_urls = [
            "https://store.toto-dream.com/dcs/subos/screen/pi04/spin011/PGSPIN01101LnkHoldCntLotResultLsttoto.form?holdCntId={}".format(rid),
            "https://toto.rakuten.co.jp/toto/result/{}/".format(rid),
            "https://toto.rakuten.co.jp/minitoto/result/{}/".format(rid),
        ]
        if expected_len == 10:
            official_result_urls.insert(1, "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId=06&meetingFiscalYear={}".format(rid, yr))
            official_result_urls.insert(2, "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId=07&meetingFiscalYear={}".format(rid, yr))
        else:
            official_result_urls.insert(1, "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId={}&meetingFiscalYear={}".format(rid, "06" if expected_len == 5 else "01", yr))

        for u in official_result_urls:
            if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date(), require_official=True) for f in all_frames):
                break
            html = fetch_url(u, 12)
            if not html:
                continue
            parsed = parse_official_result_page(html, rid, expected_len=expected_len, expected_games=official_games)
            for fk, fv in parsed.items():
                if fk in all_frames:
                    cur = actuals.get(fk)
                    if not is_result_entry_final(cur, date_map.get(fk, ""), now_jst.date(), require_official=True) or (isinstance(cur, dict) and cur.get("hs") == "-" and fv.get("hs") != "-"):
                        actuals[fk] = fv

        if all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date(), require_official=False) for f in all_frames):
            return actuals

        # 2) Jリーグ公式(/game/・search-list) ＋ スポーツナビ速報（試合日が現在節のときのみ/game/・スポナビを使用）
        is_ov = is_overseas_round_games(official_games, stats)
        pending_jl = {
            g[0]: (g[4], g[5], g[1])
            for g in official_games
            if g[1] <= now_jst.date() and not is_result_entry_final(actuals.get(str(g[0])), g[2], now_jst.date(), require_official=False)
        }
        if pending_jl and not is_ov:
            jl_live_urls = []
            # 当日〜2日前以内の進行中・直近節のみライブページ(/game/, スポナビ)を参照（過去回への他節スコア誤混入防止）
            is_recent_live_window = any(abs((now_jst.date() - v[2]).days) <= 2 for v in pending_jl.values())
            if is_recent_live_window:
                for div in ["j1", "j2", "j3"]:
                    jl_live_urls.append(("https://www.jleague.jp/{}/game/".format(div), "live_jleague"))
                    jl_live_urls.append(("https://soccer.yahoo.co.jp/jleague/category/{}/schedule/".format(div), "live_sportsnavi"))
            for div in ["j1", "j2", "j3", "leaguecup"]:
                jl_live_urls.append(("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d), "live_jleague"))

            for jl_u, src_tag in jl_live_urls:
                if not pending_jl:
                    break
                html = fetch_url(jl_u, 10)
                if not html:
                    continue
                soup = BeautifulSoup(html, "html.parser")
                for blk, txt in iter_minimal_match_blocks(soup, 260):
                    teams = extract_two_teams_from_tr(blk, stats) if blk.name == "tr" else extract_two_teams_in_order(txt, stats)
                    if len(teams) != 2:
                        continue
                    # 行内に日付があれば対象試合日との±1日整合を確認
                    m_row_md = re.search(r"(\d{1,2})[/月](\d{1,2})", txt)
                    row_date = None
                    if m_row_md:
                        try:
                            row_date = infer_date_near(int(m_row_md.group(1)), int(m_row_md.group(2)), now_jst.date())
                        except Exception:
                            row_date = None
                    thk, tak = canonical_team_key(teams[0]), canonical_team_key(teams[1])
                    for f_idx, (hn, an, exp_d) in list(pending_jl.items()):
                        if row_date is not None and abs((row_date - exp_d).days) > 1:
                            continue
                        if thk == canonical_team_key(hn) and tak == canonical_team_key(an):
                            sc = extract_live_or_final_score_from_text(txt, hn, an, source_tag=src_tag)
                            if sc and should_replace_result(actuals.get(str(f_idx)), sc):
                                actuals[str(f_idx)] = sc
                                if sc["status"] in ("final", "cancelled"):
                                    del pending_jl[f_idx]
                                break

    # 3) ESPN公開スコアボードAPIによるリアルタイム速報補完
    if not all(is_result_entry_final(actuals.get(f), date_map.get(f, ""), now_jst.date(), require_official=False) for f in all_frames):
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


def _extract_standings_tuple(nums):
    """
    順位表の数値セルから列ズレに強いスライディングウィンドウで
    (rk, pts, pl, w, d, l, gf, ga) を位置非依存で検出する。
    """
    n = len(nums)
    if n < 8:
        return None
    for i in range(n - 6):
        pl, w, d, l, gf, ga = nums[i], nums[i + 1], nums[i + 2], nums[i + 3], nums[i + 4], nums[i + 5]
        if not (1 <= pl <= 45 and w >= 0 and d >= 0 and l >= 0 and (w + d + l) == pl and 0 <= gf <= 140 and 0 <= ga <= 140):
            continue
        if i + 6 < n and nums[i + 6] != (gf - ga):
            continue
        # 直前側から pts を検出し、順位 rk は先頭列(nums[0])を最優先採用（順位変動列の誤認を防止）
        pts = None
        if i >= 1 and 0 <= nums[i - 1] <= pl * 3 + 12 and abs(nums[i - 1] - (w * 3 + d)) <= 12:
            pts = nums[i - 1]
        else:
            pts = w * 3 + d
        rk = nums[0] if (i >= 1 and 1 <= nums[0] <= 30) else (nums[i - 2] if (i >= 2 and 1 <= nums[i - 2] <= 30) else 10)
        return (rk, pts, pl, w, d, l, gf, ga)
    return None


def get_club_stats_by_league():
    """J1〜J3順位表からクラブ統計を取得（列ズレ耐性・フォーム過学習抑制 0.94〜1.06）"""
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
            parsed = _extract_standings_tuple(nums)
            if parsed and txts:
                rk, pts, pl, w, d, l, gf, ga = parsed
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
                    # 5戦運ノイズへの過学習を抑えるため 0.94〜1.06 に縮小
                    rm, rtag = round(0.94 + (fpts / 15.0) * 0.12, 3), "・直近5戦{}/15pt".format(fpts)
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


# =========================================================================
# Phase 2: Jリーグ過去試合履歴取得 ＋ 時間減衰・H/A別・対戦相手強度補正レーティング
# =========================================================================
def fetch_jleague_match_history(stats, today, existing_cache=None):
    """
    直近120日間のJ1〜J3終了試合を収集し、キャッシュとマージして返す。
    キャッシュがある場合は直近21日分のみ差分取得して通信量を抑える。
    """
    cutoff = (today - datetime.timedelta(days=150)).strftime("%Y-%m-%d")
    by_key = {}
    for item in (existing_cache or []):
        if isinstance(item, dict) and item.get("d") and item["d"] >= cutoff and item["d"] < today.strftime("%Y-%m-%d"):
            key = (item["d"], item.get("h"), item.get("a"))
            by_key[key] = item

    lookback_days = 21 if len(by_key) >= 120 else 120
    start_d = (today - datetime.timedelta(days=lookback_days)).strftime("%Y-%m-%d")
    end_d = (today - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    for div_slug, div_name in [("j1", "J1"), ("j2", "J2"), ("j3", "J3")]:
        html = fetch_url("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div_slug, start_d, end_d), 12)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for blk, txt in iter_minimal_match_blocks(soup, 260):
            if "試合終了" not in txt:
                continue
            m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", txt)
            if not m_md:
                continue
            try:
                p_date = infer_date_near(int(m_md.group(1)), int(m_md.group(2)), today)
            except Exception:
                continue
            if p_date >= today:
                continue
            teams = extract_two_teams_from_tr(blk, stats) if blk.name == "tr" else extract_two_teams_in_order(txt, stats)
            if len(teams) != 2:
                continue
            sc = extract_live_or_final_score_from_text(txt, teams[0], teams[1], source_tag="history")
            if not sc or sc.get("status") != "final":
                continue
            iso = p_date.strftime("%Y-%m-%d")
            by_key[(iso, teams[0], teams[1])] = {
                "d": iso, "div": div_name, "h": teams[0], "a": teams[1],
                "hs": int(sc["hs"]), "as": int(sc["as"])
            }

    history = sorted(by_key.values(), key=lambda x: (x["d"], x["h"], x["a"]))
    return history[-1500:]


def cap_blowout_goals(g):
    """大勝ノイズ（6-0等）によるレーティング歪みを抑制するソフト上限"""
    g_f = float(g)
    return g_f if g_f <= 4.0 else (4.0 + 0.35 * (g_f - 4.0))


def build_opponent_adjusted_ratings(history, stats, today, decay_xi=0.0065):
    """
    Phase 2 コアエンジン：
    過去試合履歴から「時間減衰（半減期約106日）× 対戦相手強度反復補正 × ホーム/アウェイ分離」の
    無次元攻守レーティング（atk_h, def_h, atk_a, def_a）を推定し stats へ付与する。
    """
    if not history or not stats:
        return stats

    by_div = {"J1": [], "J2": [], "J3": []}
    for m in history:
        h, a, div = m.get("h"), m.get("a"), m.get("div")
        if div not in by_div:
            div = (stats.get(h) or {}).get("div")
        if div not in by_div or h not in stats or a not in stats:
            continue
        try:
            md = datetime.date.fromisoformat(str(m["d"])[:10])
        except Exception:
            continue
        days_ago = max(0, (today - md).days)
        w = math.exp(-decay_xi * days_ago)
        if w < 0.08:
            continue
        by_div[div].append((h, a, cap_blowout_goals(m["hs"]), cap_blowout_goals(m["as"]), w))

    for div, matches in by_div.items():
        if len(matches) < 15:
            continue
        teams = sorted({t for h, a, _, _, _ in matches for t in (h, a)})
        w_sum = sum(w for _, _, _, _, w in matches)
        h_avg = sum(hs * w for _, _, hs, _, w in matches) / max(1e-6, w_sum)
        a_avg = sum(as_ * w for _, _, _, as_, w in matches) / max(1e-6, w_sum)
        if h_avg <= 0.4 or a_avg <= 0.4:
            continue

        # 順位表ベースの無次元事前値を初期値・正則化ターゲットに設定（小サンプル過学習防止）
        prior_atk = {t: max(0.55, min(1.75, stats[t]["atk"] / max(0.5, stats[t]["l_avg"]))) for t in teams}
        prior_def = {t: max(0.55, min(1.75, stats[t]["def_v"] / max(0.5, stats[t]["l_avg"]))) for t in teams}
        atk_all = dict(prior_atk)
        def_all = dict(prior_def)
        reg_prior = 3.5

        # 反復対戦相手強度補正（Iterative Poisson MLE with Ridge Shrinkage）
        for _ in range(18):
            num_atk = {t: reg_prior * prior_atk[t] for t in teams}
            den_atk = {t: reg_prior for t in teams}
            num_def = {t: reg_prior * prior_def[t] for t in teams}
            den_def = {t: reg_prior for t in teams}
            for h, a, hs, as_, w in matches:
                num_atk[h] += w * (hs / h_avg)
                den_atk[h] += w * def_all[a]
                num_def[a] += w * (hs / h_avg)
                den_def[a] += w * atk_all[h]

                num_atk[a] += w * (as_ / a_avg)
                den_atk[a] += w * def_all[h]
                num_def[h] += w * (as_ / a_avg)
                den_def[h] += w * atk_all[a]

            new_atk = {t: max(0.45, min(2.10, num_atk[t] / max(1e-6, den_atk[t]))) for t in teams}
            new_def = {t: max(0.45, min(2.10, num_def[t] / max(1e-6, den_def[t]))) for t in teams}
            # リーグ平均を1.0へ正規化（識別可能性保証）
            ma = sum(new_atk.values()) / len(teams)
            md_v = sum(new_def.values()) / len(teams)
            atk_all = {t: new_atk[t] / ma for t in teams}
            def_all = {t: new_def[t] / md_v for t in teams}

        # ホーム/アウェイ別の相手強度補正残差を個別推定（事前値=全体相手補正値へシュリンク）
        ha_reg = 4.0
        for t in teams:
            nh_a, dh_a, nh_d, dh_d, h_cnt = ha_reg * atk_all[t], ha_reg, ha_reg * def_all[t], ha_reg, 0
            na_a, da_a, na_d, da_d, a_cnt = ha_reg * atk_all[t], ha_reg, ha_reg * def_all[t], ha_reg, 0
            for h, a, hs, as_, w in matches:
                if h == t:
                    nh_a += w * (hs / h_avg); dh_a += w * def_all[a]
                    nh_d += w * (as_ / a_avg); dh_d += w * atk_all[a]
                    h_cnt += 1
                elif a == t:
                    na_a += w * (as_ / a_avg); da_a += w * def_all[h]
                    na_d += w * (hs / h_avg); da_d += w * atk_all[h]
                    a_cnt += 1
            stats[t]["op_atk_h"] = round(max(0.50, min(2.05, nh_a / max(1e-6, dh_a))), 3)
            stats[t]["op_def_h"] = round(max(0.50, min(2.05, nh_d / max(1e-6, dh_d))), 3)
            stats[t]["op_atk_a"] = round(max(0.50, min(2.05, na_a / max(1e-6, da_a))), 3)
            stats[t]["op_def_a"] = round(max(0.50, min(2.05, na_d / max(1e-6, da_d))), 3)
            stats[t]["op_h_cnt"] = h_cnt
            stats[t]["op_a_cnt"] = a_cnt
            stats[t]["div_h_avg"] = round(h_avg, 3)
            stats[t]["div_a_avg"] = round(a_avg, 3)

    return stats


def check_weather(home_team, iso_d, ko_str=""):
    """
    KO前後2時間のピンポイント天気予報（hourly）で雨天・強風・酷暑を判定。
    完全屋内（札幌）は全免除、開閉式屋根（神戸・名古屋・大分）は雨風を免除。
    """
    if home_team in INDOOR_STADIUM_TEAMS:
        return 1.0, "屋内ドーム"
    coords = STADIUM_COORDS.get(home_team)
    if not coords:
        return 1.0, "晴/曇"
    is_retract = home_team in RETRACTABLE_ROOF_TEAMS

    # KO時刻がある場合はhourlyでKO前後2時間のみ判定
    ko_hour = None
    if ko_str and ":" in ko_str:
        try:
            ko_hour = int(ko_str.split(":")[0])
        except Exception:
            ko_hour = None

    raw = fetch_url(
        "https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&hourly=precipitation,wind_speed_10m,temperature_2m&daily=precipitation_sum,wind_speed_10m_max&timezone=Asia%2FTokyo&start_date={}&end_date={}".format(
            coords[0], coords[1], iso_d, iso_d
        ),
        8
    )
    try:
        data = json.loads(raw) if raw else {}
        if ko_hour is not None and isinstance(data.get("hourly"), dict):
            hr = data["hourly"]
            precs = hr.get("precipitation") or []
            winds = hr.get("wind_speed_10m") or []
            temps = hr.get("temperature_2m") or []
            idx_lo = max(0, ko_hour - 1)
            idx_hi = min(len(precs), ko_hour + 3)
            if idx_hi > idx_lo:
                w_prec = sum(float(x or 0) for x in precs[idx_lo:idx_hi])
                w_wind = max(float(x or 0) for x in winds[idx_lo:min(len(winds), idx_hi)]) if winds else 0.0
                w_temp = max(float(x or 0) for x in temps[idx_lo:min(len(temps), idx_hi)]) if temps else 20.0
                if not is_retract:
                    if w_prec >= 6.0: return 0.93, "KO強雨({}mm)".format(round(w_prec, 1))
                    if w_prec >= 2.0: return 0.97, "KO雨({}mm)".format(round(w_prec, 1))
                    if w_wind >= 34.0: return 0.94, "KO強風({}km/h)".format(round(w_wind))
                if w_temp >= 32.0 and ko_hour <= 16:
                    return 0.96, "酷暑({}℃)".format(round(w_temp, 1))
                return 1.0, ("開閉屋根" if is_retract else "晴/曇")

        if is_retract:
            return 1.0, "開閉屋根"
        daily = data.get("daily") or {}
        prec = float((daily.get("precipitation_sum") or [0])[0] or 0)
        wind = float((daily.get("wind_speed_10m_max") or [0])[0] or 0)
        if prec >= 20.0: return 0.94, "強雨({}mm)".format(round(prec, 1))
        if prec >= 10.0: return 0.97, "雨({}mm)".format(round(prec, 1))
        if wind >= 38.0: return 0.95, "強風({}km/h)".format(round(wind))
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


def dc_probs_11(h_lam, a_lam, rho=-0.09):
    """0〜10点（11×11）Dixon-Coles 1x2確率計算（高得点カード打ち切り誤差<0.03%）"""
    p1 = p0 = p2 = 0.0
    exp_h, exp_a = math.exp(-h_lam), math.exp(-a_lam)
    ph = [((h_lam ** i) * exp_h / math.factorial(i)) for i in range(11)]
    pa = [((a_lam ** j) * exp_a / math.factorial(j)) for j in range(11)]
    for i in range(11):
        for j in range(11):
            p = ph[i] * pa[j]
            if i == 0 and j == 0: p *= max(0.1, 1.0 - h_lam * a_lam * rho)
            elif i == 1 and j == 0: p *= max(0.1, 1.0 + a_lam * rho)
            elif i == 0 and j == 1: p *= max(0.1, 1.0 + h_lam * rho)
            elif i == 1 and j == 1: p *= max(0.1, 1.0 - rho)
            if i > j: p1 += p
            elif i == j: p0 += p
            else: p2 += p
    tot = max(1e-9, p1 + p0 + p2)
    return [p1 / tot, p0 / tot, p2 / tot]


def calc_vote_league_dc(h_lam, a_lam, pair_draw_rate=0.25):
    rho = -0.09 - (0.015 if pair_draw_rate >= 0.29 else 0.0)
    probs = dc_probs_11(h_lam, a_lam, rho)
    r1, r2 = round(probs[0] * 100, 1), round(probs[2] * 100, 1)
    return [r1, round(max(4.0, 100.0 - r1 - r2), 1), r2]


def infer_lambda_from_market(mkt_v, rho=-0.09):
    """
    海外戦・統計欠損戦向け：2D Dixon-Coles 厳密数値逆算（座標降下法）。
    軽微な人気偏重デバイアス(γ=0.88)後の目標確率を誤差0.1pt未満で再現する (h_lam, a_lam) を算出。
    従来の線形圧縮による「バイエルン80%→59%崩壊バグ」を完全に解消。
    """
    if not mkt_v or len(mkt_v) != 3:
        return 1.38, 1.22
    s = max(1.0, sum(mkt_v))
    raw = [max(0.02, mkt_v[0] / s), max(0.05, mkt_v[1] / s), max(0.02, mkt_v[2] / s)]
    db = [raw[0] ** 0.88, (raw[1] ** 0.88) * 1.02, raw[2] ** 0.88]
    ds = sum(db)
    p1_t, p0_t, p2_t = db[0] / ds, db[1] / ds, db[2] / ds

    tot = max(1.85, min(3.60, 2.72 - (p0_t - 0.25) * 4.5))
    ratio = p1_t / max(0.02, p1_t + p2_t)
    h = max(0.30, min(3.60, tot * ratio))
    a = max(0.30, min(3.60, tot * (1.0 - ratio)))

    def _loss(hl, al):
        q = dc_probs_11(hl, al, rho)
        return (q[0] - p1_t) ** 2 + (q[1] - p0_t) ** 2 + (q[2] - p2_t) ** 2

    step = 0.40
    cur_l = _loss(h, a)
    for _ in range(20):
        improved = False
        for dh, da in ((step, 0), (-step, 0), (0, step), (0, -step), (step, -step), (-step, step), (step, step), (-step, -step)):
            nh = max(0.25, min(3.80, h + dh))
            na = max(0.25, min(3.80, a + da))
            nl = _loss(nh, na)
            if nl < cur_l:
                h, a, cur_l = nh, na, nl
                improved = True
        if not improved:
            step *= 0.5
            if step < 0.005:
                break
    return round(h, 2), round(a, 2)


def build_round_predictions(official_games, stats, home_adv, r_num, deadline, mkt_votes, actuals, jleague_info, now_jst, g3_frames, recent_dates, verified_cnt, initial_votes=None, lookahead_risk=False):
    wds, udates = ["月", "火", "水", "木", "金", "土", "日"], []
    for g in sorted(official_games, key=lambda x: x[1]):
        d = g[3].split(" ")[0]
        if d not in udates:
            udates.append(d)
    d_label = "・".join(udates[:2])
    eff_home = max(1.03, min(1.11, float(home_adv)))
    away_adv = round(2.00 - eff_home, 3)
    is_overseas_round = is_overseas_round_games(official_games, stats)
    tier_val = {"J1": 1.00, "J2": 0.84, "J3": 0.70}

    matches = []
    for g in official_games:
        f_idx, m_date, iso_d, _, hn, an = g[0], g[1], g[2], g[3], g[4], g[5]
        jl = (jleague_info or {}).get((hn, an), {})
        raw_ko = jl.get("ko") or (g[6] if len(g) > 6 and g[6] else "")
        ds_fixed = "{}月{}日({}) {}".format(m_date.month, m_date.day, wds[m_date.weekday()], raw_ko or "時刻未定")
        mkt_v = mkt_votes.get(f_idx)
        v_is_official = bool(mkt_v)
        init_v = (initial_votes or {}).get(f_idx) or (list(mkt_v) if v_is_official else None)
        v_delta = [round(mkt_v[i] - init_v[i], 1) for i in range(3)] if (v_is_official and init_v and len(init_v) == 3) else [0.0, 0.0, 0.0]

        risk_tags = []
        tailwind_tags = []
        ha_rating_used = False
        h_in, a_in = (hn in stats), (an in stats)
        is_domestic_match = (h_in or a_in or is_known_jleague_team(hn, stats) or is_known_jleague_team(an, stats))

        if is_domestic_match and (h_in or a_in):
            # 片側だけstats欠損（昇格直後・JFL/大学等）でも国内戦として扱い天候・スタメンを活かす
            default_div = stats[hn]["div"] if h_in else stats[an]["div"]
            default_lavg = stats[hn]["l_avg"] if h_in else stats[an]["l_avg"]
            hs = stats[hn] if h_in else {"div": default_div, "l_avg": default_lavg, "pl": 3, "rk": 15, "atk": default_lavg * 0.88, "def_v": default_lavg * 1.12, "draw_rate": 0.25, "trend": "[国内・統計補完]"}
            as_ = stats[an] if a_in else {"div": default_div, "l_avg": default_lavg, "pl": 3, "rk": 15, "atk": default_lavg * 0.88, "def_v": default_lavg * 1.12, "draw_rate": 0.25, "trend": "[国内・統計補完]"}
            min_pl = min(int(hs.get("pl", 0)), int(as_.get("pl", 0)))

            # 無次元攻守比（異カテゴリーでもスケール打ち消しを起こさない正しい式）
            h_atk_r = hs["atk"] / max(0.5, hs["l_avg"])
            h_def_r = hs["def_v"] / max(0.5, hs["l_avg"])
            a_atk_r = as_["atk"] / max(0.5, as_["l_avg"])
            a_def_r = as_["def_v"] / max(0.5, as_["l_avg"])

            # Phase 2: 過去試合ベースのH/A別・対戦相手強度補正レーティングをサンプル数に応じて融合
            if "op_atk_h" in hs and "op_def_a" in as_:
                wh = min(0.75, hs.get("op_h_cnt", 0) / (hs.get("op_h_cnt", 0) + 5.0))
                wa = min(0.75, as_.get("op_a_cnt", 0) / (as_.get("op_a_cnt", 0) + 5.0))
                if wh > 0.1 or wa > 0.1:
                    h_atk_r = (1.0 - wh) * h_atk_r + wh * hs["op_atk_h"]
                    h_def_r = (1.0 - wh) * h_def_r + wh * hs["op_def_h"]
                    a_atk_r = (1.0 - wa) * a_atk_r + wa * as_["op_atk_a"]
                    a_def_r = (1.0 - wa) * a_def_r + wa * as_["op_def_a"]
                    ha_rating_used = True

            base_lavg = (hs["l_avg"] + as_["l_avg"]) / 2.0
            tr = tier_val.get(hs["div"], 1.00) / max(0.5, tier_val.get(as_["div"], 1.00))
            w_mult, w_label = check_weather(hn, iso_d, raw_ko)
            t_mult, t_tag = calc_travel_penalty(hn, an)
            is_ann, lu_tag = evaluate_lineup_status(m_date, raw_ko, now_jst, bool(jl.get("announced", False)))

            # 異カテゴリー強度比は直接適用（sqrtで過小評価しない）
            h_rel = base_lavg * h_atk_r * a_def_r * eff_home * w_mult * tr
            a_rel = base_lavg * a_atk_r * h_def_r * away_adv * w_mult * t_mult / tr

            # 終盤モチベーション（残留争い17位以下 vs 中位7〜13位）
            if hs["div"] == as_["div"] and min_pl >= 30:
                if hs["rk"] >= 17 and 7 <= as_["rk"] <= 13:
                    h_rel *= 1.035; a_rel *= 0.975; risk_tags.append("残留必死(H)")
                elif as_["rk"] >= 17 and 7 <= hs["rk"] <= 13:
                    a_rel *= 1.035; h_rel *= 0.975; risk_tags.append("残留必死(A)")

            pair_dr = round((hs["draw_rate"] + as_["draw_rate"]) / 2.0, 3)
            if pair_dr >= 0.29:
                risk_tags.append("ドロー警戒({}%)".format(int(pair_dr * 100)))

            # 過密疲労（適正化: 中2日 0.94/1.04, 中3日 0.97/1.02）
            for side, tm in [("H", hn), ("A", an)]:
                pd = (recent_dates or {}).get(tm)
                if pd and pd < m_date:
                    rd = (m_date - pd).days - 1
                    if rd <= 2:
                        if side == "H": h_rel *= 0.94; a_rel *= 1.04
                        else: a_rel *= 0.94; h_rel *= 1.04
                        risk_tags.append("過密疲労({}:中{}日)".format(side, max(0, rd)))
                    elif rd == 3:
                        if side == "H": h_rel *= 0.97; a_rel *= 1.02
                        else: a_rel *= 0.97; h_rel *= 1.02
                        risk_tags.append("過密疲労({}:中3日)".format(side))

            # 堅守ロースコアは期待総得点 <= 2.25 の試合のみ付与（強豪打ち合いでの誤発火防止）
            if h_def_r < 0.88 and a_def_r < 0.88 and (h_rel + a_rel) <= 2.25:
                risk_tags.append("堅守ロースコア")

            h_lam = round(max(0.35, min(3.40, h_rel)), 2)
            a_lam = round(max(0.30, min(3.20, a_rel)), 2)
            is_ov_match = False
            ha_lbl = "・H/A相手補正済" if ha_rating_used else ""
            ana = "[{} | 天候:{}{}{}{} | {}] H:{} {} / A:{} {}".format(
                ds_fixed, w_label, ha_lbl, (" / " + t_tag if t_tag else ""),
                (" / " + "・".join(risk_tags) if risk_tags else ""), lu_tag, hn, hs["trend"], an, as_["trend"]
            )
        else:
            min_pl = 0
            pair_dr = 0.25
            is_ann, lu_tag = evaluate_lineup_status(m_date, raw_ko, now_jst, False)
            h_lam, a_lam = infer_lambda_from_market(mkt_v)
            is_ov_match = True
            # 海外戦は属性フラグ is_overseas=True で管理し、risk_tags へは入れない（Sランク復活！）
            ana = "[{} | 海外対象試合 | {}] 2D Dixon-Coles市場逆算モデル適用".format(ds_fixed, lu_tag)

        # 投票率時系列急変（スマートマネー検知: ±6pt以上の変動）
        if v_delta[0] <= -6.0:
            risk_tags.append("市場急落(H:{:+.0f}pt)".format(v_delta[0]))
        elif v_delta[0] >= 6.0:
            tailwind_tags.append("市場急騰(H:{:+.0f}pt)".format(v_delta[0]))
        if v_delta[2] <= -6.0:
            risk_tags.append("市場急落(A:{:+.0f}pt)".format(v_delta[2]))
        elif v_delta[2] >= 6.0:
            tailwind_tags.append("市場急騰(A:{:+.0f}pt)".format(v_delta[2]))

        matches.append({
            "f": f_idx, "grp": "A" if f_idx <= 5 else ("B" if f_idx <= 10 else "C"),
            "match_date": iso_d,
            "h": hn, "a": an,
            "v": mkt_v if v_is_official else calc_vote_league_dc(h_lam, a_lam, pair_dr),
            "initial_v": init_v,
            "v_delta": v_delta,
            "v_is_official": v_is_official,
            "is_overseas": is_ov_match,
            "min_pl": min_pl,
            "ha_rating_used": ha_rating_used,
            "ko": raw_ko, "lineup_confirmed": is_ann,
            "pair_draw_rate": pair_dr, "risk_tags": risk_tags, "tailwind_tags": tailwind_tags,
            "h_xg": h_lam, "h_xga": a_lam, "a_xg": a_lam, "a_xga": h_lam, "analysis": ana
        })

    tag_ov = " [海外]" if is_overseas_round else ""
    rk = "{}{} (開催: {} / {})".format(r_num, tag_ov, d_label, deadline)
    return rk, {
        "title": "{}{} | 開催日: {} | 締切: {} (公式指定全{}試合)".format(r_num, tag_ov, d_label, deadline, len(matches)),
        "is_overseas": is_overseas_round, "verified_sources": verified_cnt,
        "lookahead_risk": bool(lookahead_risk),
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

    # 部分取得失敗時の既存統計消失を防ぐマージ方式
    st = dict(existing.get("club_stats")) if isinstance(existing.get("club_stats"), dict) else {}
    fresh_st = get_club_stats_by_league()
    st.update(fresh_st)

    # Phase 2: 過去試合履歴を取得し、H/A別・対戦相手強度補正レーティングを算出
    match_history = fetch_jleague_match_history(st, today, existing.get("match_history_cache"))
    st = build_opponent_adjusted_ratings(match_history, st, today)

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
        initial_votes = {}
        downgrade_blocked = False

        for old_k, old_v in list(rounds.items()):
            if old_k.startswith(r_num) and isinstance(old_v, dict):
                old_act = old_v.get("actual_results")
                if isinstance(old_act, dict):
                    prev_actuals.update(old_act)
                old_matches = old_v.get("matches") if isinstance(old_v.get("matches"), list) else []
                # ダウングレード防止ガード：既存の本戦13試合（または10試合）を一時取得失敗の5試合で潰さない
                if len(old_matches) > len(games):
                    downgrade_blocked = True
                    prev_obj = old_v
                    prev_key = old_k
                    break
                if len(old_matches) == len(games):
                    prev_obj = old_v
                    prev_key = old_k
                    for pm in old_matches:
                        if not isinstance(pm, dict):
                            continue
                        f_i = int(pm.get("f", 0))
                        if pm.get("v_is_official") and isinstance(pm.get("v"), list) and len(pm["v"]) == 3:
                            prev_votes[f_i] = pm["v"]
                        if isinstance(pm.get("initial_v"), list) and len(pm["initial_v"]) == 3:
                            initial_votes[f_i] = pm["initial_v"]
                        elif f_i in prev_votes:
                            initial_votes[f_i] = prev_votes[f_i]
                del rounds[old_k]

        if downgrade_blocked and prev_obj is not None:
            # ダウングレード防止で既存試合を保持する際も、速報・結果更新(update_existing_rounds_actual_results)は必ず実行させる
            processed_rids.discard(rid)
            print("[GUARD KEEP] {}: 既存{}試合を保持（一時取得{}試合への退行を防止・速報更新は継続）".format(r_num, len(prev_obj.get("matches", [])), len(games)))
            latest_rk = prev_key
            continue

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
            # 部分的prev_votes欠損時でも未取得枠だけ公式投票率を補完
            if len(prev_votes) < len(games):
                is_ov_frozen = is_overseas_round_games(games, st)
                late_mkt = get_official_vote_rates(rid, is_overseas=is_ov_frozen, game_count=len(games))
                for pm in prev_obj.get("matches", []):
                    if not isinstance(pm, dict):
                        continue
                    f_no = int(pm.get("f", 0))
                    if f_no not in prev_votes and f_no in late_mkt:
                        pm["v"] = late_mkt[f_no]
                        pm["v_is_official"] = True
                        if not pm.get("initial_v"):
                            pm["initial_v"] = list(late_mkt[f_no])
                        if is_ov_frozen or pm.get("is_overseas") or "海外戦" in (pm.get("risk_tags") or []):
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
        mkt = get_official_vote_rates(rid, is_overseas=is_ov, game_count=len(games))
        for pf, pv in prev_votes.items():
            mkt.setdefault(pf, pv)

        jl = fetch_jleague_live_schedule_and_lineups(games, st, now_jst)
        rd = fetch_recent_match_dates(games, st)

        # 締切後に初回生成された回は試合後順位表混入リスクとして lookahead_risk=True を記録
        rk, obj = build_round_predictions(
            games, st, DEFAULT_HOME_ADV, r_num, deadline, mkt, act, jl, now_jst, g3_frames, rd, verified_cnt,
            initial_votes=initial_votes, lookahead_risk=is_closed
        )
        rounds[rk] = obj
        latest_rk = rk
        if dl_dt and dl_dt > now_jst:
            upcoming_by_deadline.append((dl_dt, rk))
        elif not is_closed and dl_dt is None and max_d >= today:
            upcoming_by_deadline.append((datetime.datetime(max_d.year, max_d.month, max_d.day, 23, 59, tzinfo=datetime.timezone(datetime.timedelta(hours=9))), rk))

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
        "model_params": {"home_adv": DEFAULT_HOME_ADV, "version": "v8_1_live_resilient"},
        "club_stats": st,
        "match_history_cache": match_history,
        "rounds": rounds
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(out_data, f, ensure_ascii=False, indent=2, allow_nan=False)
    embed_data_into_html(out_data)


if __name__ == "__main__":
    main()
