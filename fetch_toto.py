import json
import math
import os
import re
import hashlib
import datetime
import unicodedata
import urllib.request
from bs4 import BeautifulSoup

DATA_FILE = "data.json"
HTML_FILE = "index.html"
DEFAULT_HOME_ADV = 1.11  # v6.5 実測較正（ホーム1.11 / アウェイ0.89）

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

INVALID_TEAM_KEYWORDS = [
    "開催日", "試合日", "競技場", "スタジアム", "指定試合", "ホーム", "アウェイ",
    "対戦カード", "投票率", "販売終了", "締切", "結果", "くじ", "払戻", "合計",
    "未発表", "中止", "延期", "一覧", "スケジュール", "購入", "ネット決済", "データ"
]

VERIFIED_ROUND_RESULTS = {
    "1672": {
        "1": {"hs": 1, "as": 1, "res": "0"}, "2": {"hs": 1, "as": 1, "res": "0"},
        "3": {"hs": 3, "as": 2, "res": "1"}, "4": {"hs": 5, "as": 4, "res": "1"},
        "5": {"hs": 1, "as": 3, "res": "2"}, "6": {"hs": 1, "as": 6, "res": "2"},
        "7": {"hs": 1, "as": 2, "res": "2"}, "8": {"hs": 4, "as": 0, "res": "1"},
        "9": {"hs": 0, "as": 2, "res": "2"}, "10": {"hs": 2, "as": 3, "res": "2"},
        "11": {"hs": 2, "as": 2, "res": "0"}, "12": {"hs": 1, "as": 0, "res": "1"},
        "13": {"hs": 2, "as": 1, "res": "1"}
    },
    "1676": {
        "1": {"hs": 3, "as": 2, "res": "1"}, "2": {"hs": 0, "as": 0, "res": "0"},
        "3": {"hs": 1, "as": 0, "res": "1"}, "4": {"hs": 1, "as": 1, "res": "0"},
        "5": {"hs": 2, "as": 2, "res": "0"}, "6": {"hs": 0, "as": 1, "res": "2"},
        "7": {"hs": 0, "as": 0, "res": "0"}, "8": {"hs": 1, "as": 0, "res": "1"},
        "9": {"hs": 1, "as": 1, "res": "0"}, "10": {"hs": 0, "as": 1, "res": "2"},
        "11": {"hs": 1, "as": 0, "res": "1"}, "12": {"hs": 1, "as": 1, "res": "0"},
        "13": {"hs": 3, "as": 1, "res": "1"}
    },
    "1677": {
        "1": {"hs": 1, "as": 1, "res": "0"}, "2": {"hs": 3, "as": 2, "res": "1"},
        "3": {"hs": 1, "as": 2, "res": "2"}, "4": {"hs": 2, "as": 0, "res": "1"},
        "5": {"hs": 3, "as": 0, "res": "1"}
    },
    "1678": {
        "1": {"hs": 3, "as": 5, "res": "2"}, "2": {"hs": 1, "as": 1, "res": "0"},
        "3": {"hs": 1, "as": 2, "res": "2"}, "4": {"hs": 1, "as": 1, "res": "0"},
        "5": {"hs": 0, "as": 1, "res": "2"}, "6": {"hs": 3, "as": 2, "res": "1"},
        "7": {"hs": 2, "as": 1, "res": "1"}, "8": {"hs": 2, "as": 4, "res": "2"},
        "9": {"hs": 2, "as": 1, "res": "1"}, "10": {"hs": 1, "as": 1, "res": "0"},
        "11": {"hs": 0, "as": 0, "res": "0"}, "12": {"hs": 0, "as": 0, "res": "0"},
        "13": {"hs": 2, "as": 1, "res": "1"}
    }
}


def load_existing_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    d.setdefault("rounds", {})
                    d.setdefault("model_params", {"home_adv": DEFAULT_HOME_ADV})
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
            for enc in ["utf-8", "cp932", "shift_jis", "euc-jp"]:
                try:
                    txt = raw.decode(enc)
                    if len(txt) > 150:
                        return txt
                except Exception:
                    continue
    except Exception as e:
        print("[Fetch failed]", url, e)
    return ""


def norm_team(name):
    nfkc = unicodedata.normalize("NFKC", name or "")
    nfkc = re.sub(r"[\(（\[【][^\)）\]】]{0,12}[\)）\]】]", "", nfkc)
    clean = re.sub(r"\s+", "", nfkc).strip("・-－ー:/|")
    for k in sorted(TEAM_ALIAS_MAP.keys(), key=len, reverse=True):
        v = TEAM_ALIAS_MAP[k]
        if k in clean or v == clean:
            return v
    return clean


def canonical_team_key(name):
    return re.sub(r"[・\.\-\s]", "", norm_team(name)).lower()


def is_valid_team_name(name):
    if not name:
        return False
    # 1文字の正規Jリーグ略称（「柏」など）を必ず許可
    if name in STADIUM_COORDS or name in TEAM_ALIAS_MAP.values():
        return True
    if len(name) < 2 or len(name) > 26:
        return False
    if re.fullmatch(r"[\d\W_]+", name) or re.search(r"\d{1,2}[:/月]\d{1,2}|[%％]|円", name):
        return False
    return not any(kw in name for kw in INVALID_TEAM_KEYWORDS)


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
    """HTML表の<tr>セル構造からホーム・アウェイを抽出（海外クラブ名完全対応）"""
    cells = [unicodedata.normalize("NFKC", c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
    # 1) 独立した VS / vs / 対 セルの左右（toto公式・楽天スケジュール表の標準構造）
    for i, c in enumerate(cells):
        if re.fullmatch(r"(?:vs|VS|Vs|対)", c.strip()) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    # 2) 1セル内に "チームA vs チームB"
    for c in cells:
        parts = re.split(r"\s*(?:vs|VS|Vs|対)\s*", c.strip())
        if len(parts) == 2:
            h, a = norm_team(parts[0]), norm_team(parts[1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    # 3) スコアセル ("2-1") または楽天投票画面 ("引き分け") の左右
    for i, c in enumerate(cells):
        if (re.fullmatch(r"\d\s*[-－ー]\s*\d", c.strip()) or "引き分け" in c) and 0 < i < len(cells) - 1:
            h, a = norm_team(cells[i - 1]), norm_team(cells[i + 1])
            if is_valid_team_name(h) and is_valid_team_name(a) and h != a:
                return [h, a]
    return extract_two_teams_in_order(" ".join(cells), stats)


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
    """ネストされた子テーブルの影響を受けないよう、対象<table>直下の<tr>のみを解析する"""
    wds = ["月", "火", "水", "木", "金", "土", "日"]
    frame_map = {}
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    for tr in direct_trs:
        cells = [unicodedata.normalize("NFKC", c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
        row_txt = " ".join(cells)
        if len(row_txt) < 6 or len(row_txt) > 320:
            continue
        f_idx = None
        for c in cells[:4]:
            m = re.fullmatch(r"(?:第)?0?([1-9]|1[0-3])(?:枠)?", c.strip())
            if m and 1 <= int(m.group(1)) <= max_frame:
                f_idx = int(m.group(1))
                break
        if f_idx is None or f_idx in frame_map:
            continue
        teams = extract_two_teams_from_tr(tr, stats)
        if len(teams) != 2:
            continue
        match_d = today
        m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", row_txt)
        if m_md:
            try:
                mon, day = int(m_md.group(1)), int(m_md.group(2))
                yr = today.year + (1 if today.month == 12 and mon == 1 else (-1 if today.month == 1 and mon == 12 else 0))
                match_d = datetime.date(yr, mon, day)
            except Exception:
                pass
        m_ko = re.search(r"\b([012]?\d:[0-5]\d)\b", row_txt)
        ko_str = m_ko.group(1).zfill(5) if m_ko else ""
        d_str = "{}月{}日({}) {}".format(match_d.month, match_d.day, wds[match_d.weekday()], ko_str or "14:00")
        frame_map[f_idx] = (f_idx, match_d, match_d.strftime("%Y-%m-%d"), d_str, teams[0], teams[1], ko_str)
    return [frame_map[k] for k in sorted(frame_map.keys())]


def extract_deadline_from_text(text):
    nfkc = unicodedata.normalize("NFKC", text or "")
    for pat in [
        r"販売終了日[^\d]{0,12}(\d{4}年\d{1,2}月\d{1,2}日(?:\([月火水木金土日]\))?)[^\d]{0,30}ネット決済\)?\s*(\d{1,2}:\d{2})",
        r"(?:販売終了|ネット決済)[^\d]{0,18}(\d{4}年\d{1,2}月\d{1,2}日(?:\([月火水木金土日]\))?)\s*(\d{1,2}:\d{2})"
    ]:
        m = re.search(pat, nfkc)
        if m:
            return "{} {}締切".format(m.group(1), m.group(2).zfill(5))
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


def parse_official_lot_info_sections(html, stats, today):
    """
    ガード②（セクション見出し厳格紐づけ・テーブル内見出し対応）:
    store.toto-dream.com の「第XXXX回 toto くじ情報」等の見出しは<table>の<td>/<th>内に
    配置されるため、テーブル内外を問わず見出しセルを文書順で追跡し、直後の対戦表<table>を
    厳密に1対1紐づけする。
    """
    sections = {}
    if not html:
        return sections
    soup = BeautifulSoup(html, "html.parser")
    cur_rid, cur_lot = "", ""
    # 公式ページのセクション見出し形式: "第1678回 toto くじ情報" / "第1677回 mini toto-A組 くじ情報" 等
    lot_strict = re.compile(r"第\s*(\d{4})\s*回\s*(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto)\s*くじ情報")
    lot_loose = re.compile(r"第\s*(\d{4})\s*回\s*(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|toto)(?:\s|$)")

    for el in soup.find_all(["h1", "h2", "h3", "h4", "caption", "p", "div", "th", "td", "table"]):
        if el.name != "table":
            if el.find("table") is not None:
                continue
            txt = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
            if not txt or len(txt) > 120:
                continue
            m = lot_strict.search(txt)
            if not m and el.name in ("h1", "h2", "h3", "h4", "caption", "th") and el.find("a") is None:
                m = lot_loose.search(txt)
            if m:
                cur_rid = m.group(1)
                raw = re.sub(r"\s+", "", m.group(2)).lower()
                cur_lot = "goal3" if "goal3" in raw else ("miniA" if "a組" in raw else ("miniB" if "b組" in raw else "toto"))
                sections.setdefault(cur_rid, {"toto": [], "miniA": [], "goal3": [], "deadline": ""})
        else:
            if not cur_rid:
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
    """ガード③: ページタイトル・見出しが要求回号と一致するか検証（別回フォールバック排除）"""
    if not expected_rid:
        return True
    hdrs = " ".join(unicodedata.normalize("NFKC", t.get_text(" ", strip=True)) for t in soup.find_all(["title", "h1", "h2", "h3", "caption"]))
    found = re.findall(r"第\s*(\d{4})\s*回", hdrs)
    if found:
        return expected_rid in found
    found_b = re.findall(r"第\s*(\d{4})\s*回", unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))[:2000])
    return bool(found_b and (found_b[0] == expected_rid or expected_rid in found_b[:3]))


def parse_rakuten_schedule_page(html, expected_rid, stats, today):
    """楽天totoスケジュールページ（/toto/schedule/{rid}/ 等）から本戦/miniAとGOAL3を抽出"""
    if not html:
        return "", [], []
    soup = BeautifulSoup(html, "html.parser")
    if not verify_page_round_id(soup, expected_rid):
        return "", [], []
    dl = extract_deadline_from_text(soup.get_text(" ", strip=True))
    best_main, best_g3 = [], []
    for tbl in soup.find_all("table"):
        g = parse_direct_table_rows(tbl, stats, today, 13)
        if validate_games(g, (13, 5)) and len(g) > len(best_main):
            best_main = g
        elif validate_games(g, (3,)) and not best_g3:
            best_g3 = g
    return dl, best_main, best_g3


def map_goal3_frames(official_games, goal3_games):
    if not official_games or len(goal3_games) != 3:
        return [1, 2, 3]
    p2f = {(canonical_team_key(g[4]), canonical_team_key(g[5])): g[0] for g in official_games}
    frames = [p2f.get((canonical_team_key(g3[4]), canonical_team_key(g3[5]))) for g3 in goal3_games]
    frames = [f for f in frames if f]
    return frames if len(set(frames)) == 3 else [1, 2, 3]


def fetch_all_official_rounds(stats, today, existing_rounds=None):
    """発表済みの全開催回（第1677回・第1678回海外・第1679回以降）を網羅取得＋多重検証"""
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

    results, seen_sigs = [], {}
    for rid in [str(x) for x in sorted(rids) if x >= scan_min]:
        sec = combined.get(rid)
        if not sec or (not sec.get("toto") and not sec.get("miniA")):
            h_ind = fetch_url("https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form?holdCntId={}".format(rid), 12)
            sec = parse_official_lot_info_sections(h_ind, stats, today).get(rid)

        primary = (sec.get("toto") or sec.get("miniA")) if sec else []
        deadline = (sec.get("deadline") or "公式スケジュール準拠") if sec else "公式スケジュール準拠"
        g3_games = sec.get("goal3", []) if sec else []
        verified = 1 if primary else 0

        # ガード④: 楽天totoスケジュールページ（/toto/schedule/{rid}/ 優先）とクロスチェック
        for ru in [
            "https://toto.rakuten.co.jp/toto/schedule/{}/".format(rid),
            "https://toto.rakuten.co.jp/minitoto/schedule/{}/".format(rid),
            "https://toto.rakuten.co.jp/toto/vote/voteTotoChoiceSchedule/{}/".format(rid),
        ]:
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
                elif not primary:
                    primary, verified = r_games, 1
                    break

        if not validate_games(primary, (13, 5)):
            continue

        # ガード⑤: 別開催回と完全に同一のカードセットが混入した場合は却下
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
    """
    公式投票率取得（PC版 PGSPIN00301InitVoteRate.form 優先＋12月日付誤認バグ修正済）。
    セル単位で枠番号を判定するため、行頭が "12/09" でも12枠と誤認しない。
    """
    votes = {}
    if not rid:
        return votes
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
        last_f_idx = None
        for tr in soup.find_all("tr"):
            cells = [unicodedata.normalize("NFKC", c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
            if not cells:
                continue
            f_idx = None
            for c in cells[:4]:
                m_f = re.fullmatch(r"(?:第)?0?([1-9]|1[0-3])(?:枠)?", c.strip())
                if m_f:
                    f_idx = int(m_f.group(1))
                    last_f_idx = f_idx
                    break
            row_txt = " ".join(cells)
            pcts = [float(x) for x in re.findall(r"(\d{1,3}(?:\.\d+)?)\s*[%％]", row_txt)]
            target_f = f_idx or last_f_idx
            if target_f and len(pcts) >= 3 and 95.0 <= sum(pcts[:3]) <= 105.0:
                votes[target_f] = [round(pcts[0], 1), round(pcts[1], 1), round(pcts[2], 1)]
        if len(votes) >= 5:
            break
    return votes


def calc_travel_penalty(h_team, a_team):
    c1, c2 = STADIUM_COORDS.get(h_team), STADIUM_COORDS.get(a_team)
    if not c1 or not c2:
        return 1.0, ""
    lat1, lon1, lat2, lon2 = map(math.radians, [c1[0], c1[1], c2[0], c2[1]])
    km = int(12742.0 * math.asin(math.sqrt(math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)))
    return (0.97, "遠征{}km".format(km)) if km >= 800 else ((0.98, "遠征{}km".format(km)) if km >= 500 else (1.0, ""))


def fetch_recent_match_dates(official_games, stats):
    if not official_games or sum(1 for g in official_games if g[4] in stats or g[5] in stats) == 0:
        return {}
    dates = [g[1] for g in official_games]
    min_d, max_d = (min(dates) - datetime.timedelta(days=8)).strftime("%Y-%m-%d"), (max(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    last_played, ref_year = {}, min(dates).year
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
                mon, day = int(m_md.group(1)), int(m_md.group(2))
                yr = ref_year + (1 if min(dates).month == 12 and mon == 1 else (-1 if min(dates).month == 1 and mon == 12 else 0))
                p_date = datetime.date(yr, mon, day)
            except Exception:
                continue
            for tm in extract_two_teams_in_order(txt, stats):
                if tm not in last_played or p_date > last_played[tm]:
                    last_played[tm] = p_date
    return last_played


def fetch_jleague_live_schedule_and_lineups(official_games, stats, now_jst):
    if not official_games or sum(1 for g in official_games if g[4] in stats or g[5] in stats) == 0:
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
            ko_m = re.search(r"\b([012]?\d:[0-5]\d)\b", txt)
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


def extract_score_from_row_text(row_txt):
    cleaned = re.sub(r"\d{4}[年/-]\d{1,2}[月/-]\d{1,2}日?|\d{1,2}[月/]\d{1,2}日?|\b[012]?\d:[0-5]\d(?:\s*KO)?\b|\d+(?:\.\d+)?\s*[%％]", " ", unicodedata.normalize("NFKC", row_txt))
    cleaned = re.sub(r"^(?:第\s*)?0?(?:[1-9]|1[0-3])(?:\s*枠)?\b", " ", cleaned.strip())
    for pat in [r"(?<![\d.])([0-9])[\s.]*(?:試合終了|終了)[\s.]*([0-9])(?![\d.])", r"(?<![\d.])([0-9])\s*[-－ー〜~対]\s*([0-9])(?![\d.])"]:
        m = re.search(pat, cleaned)
        if m:
            hs, as_ = int(m.group(1)), int(m.group(2))
            return {"hs": hs, "as": as_, "res": "1" if hs > as_ else ("0" if hs == as_ else "2")}
    return None


def parse_result_table_by_cells(tbl, expected_max_frame=13):
    """
    公式くじ結果テーブルからセル単位で「枠番号(No)」「試合結果(X-Y)」「くじ結果(1/0/2)」を厳密抽出する。
    海外クラブ名の略称表記揺れ（バイエルン vs バイエルンミュンヘン）に左右されない。
    """
    direct_trs = [tr for tr in tbl.find_all("tr") if tr.find_parent("table") == tbl]
    found = {}
    for tr in direct_trs:
        cells = [unicodedata.normalize("NFKC", c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
        if len(cells) < 4:
            continue

        # 1) 枠番号セルを先頭4列から検出（"1" / "1." / "01" 等）
        f_idx = None
        for c in cells[:4]:
            m_f = re.fullmatch(r"(?:第)?0?([1-9]|1[0-3])(?:枠|\.)?", c.strip())
            if m_f:
                v = int(m_f.group(1))
                if 1 <= v <= expected_max_frame:
                    f_idx = v
                    break
        if f_idx is None or f_idx in found:
            continue

        # 2) スコアセル ("3-5", "1 - 1" 等) を検出
        hs, as_, res_from_score = None, None, None
        for c in cells:
            m_sc = re.fullmatch(r"([0-9])\s*[-－ー]\s*([0-9])", c.strip())
            if m_sc:
                hs, as_ = int(m_sc.group(1)), int(m_sc.group(2))
                res_from_score = "1" if hs > as_ else ("0" if hs == as_ else "2")
                break

        # 3) 末尾のくじ結果セル ("1" / "0" / "2") を検出
        res_cell = None
        last_c = cells[-1].strip()
        if last_c in ("1", "0", "2"):
            res_cell = last_c

        if hs is not None and as_ is not None:
            # スコアとくじ結果セルが両方ある場合、整合性を確認（PK戦等の特殊時のみくじ結果優先）
            final_res = res_cell if res_cell in ("1", "0", "2") else res_from_score
            found[str(f_idx)] = {"hs": hs, "as": as_, "res": final_res}
        elif res_cell is not None and any(c.strip() in ("-", "－", "ー") for c in cells):
            # 楽天toto結果ページ（スコア"－"・くじ結果"1/0/2"のみ）のフォールバック
            found[str(f_idx)] = {"hs": "-", "as": "-", "res": res_cell}
    return found


def parse_official_result_page(html, rid, expected_len=13):
    """
    toto公式くじ結果ページ（PGSPIN01101 / PGSPIN01401）から該当開催回・該当くじ種（toto / mini toto-A組）の
    結果テーブルだけをセクション見出し単位で厳密抽出する。
    """
    if not html:
        return {}
    soup = BeautifulSoup(html, "html.parser")
    full_txt = unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))
    # ページ全体に対象回号が存在しない場合は別回ページとみなして破棄
    if not re.search(r"第\s*{}\s*回".format(re.escape(str(rid))), full_txt):
        return {}

    target_lot = "miniA" if expected_len == 5 else "toto"
    cur_rid, cur_lot = "", ""
    lot_re = re.compile(r"第\s*(\d{4})\s*回\s*(mini\s*toto[\s\-ー]*A組|mini\s*toto[\s\-ー]*B組|toto\s*GOAL3|BIG|toto)")
    best_by_lot = {"toto": {}, "miniA": {}, "big": {}}

    for el in soup.find_all(["h1", "h2", "h3", "h4", "caption", "p", "div", "th", "td", "table"]):
        if el.name != "table":
            if el.find("table") is not None:
                continue
            txt = unicodedata.normalize("NFKC", el.get_text(" ", strip=True))
            if not txt or len(txt) > 120:
                continue
            m = lot_re.search(txt)
            if m:
                cur_rid = m.group(1)
                raw = re.sub(r"\s+", "", m.group(2)).lower()
                if "goal3" in raw:
                    cur_lot = "goal3"
                elif "a組" in raw:
                    cur_lot = "miniA"
                elif "b組" in raw:
                    cur_lot = "miniB"
                elif "big" in raw:
                    cur_lot = "big"
                else:
                    cur_lot = "toto"
        else:
            if cur_rid != str(rid) or cur_lot not in ("toto", "miniA", "big"):
                continue
            parsed = parse_result_table_by_cells(el, expected_max_frame=expected_len)
            if len(parsed) > len(best_by_lot[cur_lot]):
                best_by_lot[cur_lot] = parsed

    if len(best_by_lot[target_lot]) >= expected_len:
        return best_by_lot[target_lot]
    if expected_len == 13 and len(best_by_lot["big"]) >= 13:
        return best_by_lot["big"]

    # セクション見出しが無い単一結果ページ（BIG詳細・楽天結果等）向けフォールバック
    if verify_page_round_id(soup, str(rid)):
        best_any = {}
        for tbl in soup.find_all("table"):
            parsed = parse_result_table_by_cells(tbl, expected_max_frame=expected_len)
            if len(parsed) > len(best_any):
                best_any = parsed
        if len(best_any) >= expected_len:
            return best_any

    return best_by_lot[target_lot] or best_by_lot["toto"] or best_by_lot["miniA"]


def fetch_actual_results_for_round(rid, official_games, stats, now_jst, prev_actuals=None):
    actuals = dict(prev_actuals) if isinstance(prev_actuals, dict) else {}
    for k, v in VERIFIED_ROUND_RESULTS.get(str(rid), {}).items():
        # 既存のスコア欠損("-")があれば検証済みスコアで上書き補完
        if k not in actuals or actuals[k].get("hs") == "-":
            actuals[k] = dict(v)

    if not official_games:
        return actuals
    expected_len = len(official_games)
    all_frames = {str(g[0]) for g in official_games}

    # 全枠のスコアが確定済みなら通信不要
    if all(f in actuals and actuals[f].get("hs") != "-" for f in all_frames):
        return actuals

    # 試合開始日（最古の試合日）が本日以前であれば結果ページを必ず確認する
    min_match_date = min(g[1] for g in official_games)
    if now_jst.date() < min_match_date:
        return actuals

    dates_needed = [g[1] for g in official_games if g[1] <= now_jst.date()]
    min_d = min(dates_needed).strftime("%Y-%m-%d")
    max_d = max(dates_needed).strftime("%Y-%m-%d")
    yr = min(dates_needed).year

    # 1) toto公式・BIG公式・楽天totoの結果ページを枠番号＋スコアセルで厳密パース（海外戦・略称完全対応）
    official_result_urls = [
        "https://store.toto-dream.com/dcs/subos/screen/pi04/spin011/PGSPIN01101LnkHoldCntLotResultLsttoto.form?holdCntId={}".format(rid),
        "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId={}&meetingFiscalYear={}".format(rid, "06" if expected_len == 5 else "01", yr),
        "https://store.toto-dream.com/dcs/subos/screen/pi05/spin014/PGSPIN01401LnkHoldCntLotResultLstBIG.form?holdCntId={}".format(rid),
        "https://toto.rakuten.co.jp/toto/result/{}/".format(rid),
    ]
    for u in official_result_urls:
        if all(f in actuals and actuals[f].get("hs") != "-" for f in all_frames):
            break
        html = fetch_url(u, 12)
        if not html:
            continue
        parsed = parse_official_result_page(html, rid, expected_len=expected_len)
        for fk, fv in parsed.items():
            if fk in all_frames:
                if fk not in actuals or (actuals[fk].get("hs") == "-" and fv.get("hs") != "-"):
                    actuals[fk] = fv

    if all(f in actuals and actuals[f].get("hs") != "-" for f in all_frames):
        return actuals

    # 2) Jリーグ公式日程ページからの速報補完（Jリーグ戦のみ）
    finished = {g[0]: (g[4], g[5]) for g in official_games if str(g[0]) not in actuals or actuals[str(g[0])].get("hs") == "-"}
    if any(hn in stats or an in stats for hn, an in finished.values()):
        for div in ["j1", "j2", "j3"]:
            if not finished:
                break
            html = fetch_url("https://www.jleague.jp/{}/match/search-list/?startdate={}&enddate={}&period=custom".format(div, min_d, max_d), 12)
            if not html:
                continue
            soup = BeautifulSoup(html, "html.parser")
            for tr in soup.find_all("tr"):
                txt = unicodedata.normalize("NFKC", tr.get_text(" ", strip=True))
                if not (6 <= len(txt) <= 240):
                    continue
                teams = extract_two_teams_from_tr(tr, stats)
                if len(teams) != 2:
                    continue
                thk, tak = canonical_team_key(teams[0]), canonical_team_key(teams[1])
                for f_idx, (hn, an) in list(finished.items()):
                    if thk == canonical_team_key(hn) and tak == canonical_team_key(an):
                        sc = extract_score_from_row_text(txt)
                        if sc:
                            actuals[str(f_idx)] = sc
                            del finished[f_idx]
    return actuals


def update_existing_rounds_actual_results(rounds_dict, stats, now_jst):
    today = now_jst.date()
    for rk, r_obj in rounds_dict.items():
        if not isinstance(r_obj, dict) or not r_obj.get("matches"):
            continue
        m_rid = re.search(r"第(\d{4})回", rk + " " + str(r_obj.get("title", "")))
        if not m_rid:
            continue
        games = []
        for m in r_obj["matches"]:
            m_date = today
            m_md = re.search(r"(\d{1,2})月(\d{1,2})日", m.get("analysis", ""))
            if m_md:
                try:
                    mon, day = int(m_md.group(1)), int(m_md.group(2))
                    yr = today.year + (1 if today.month == 12 and mon == 1 else (-1 if today.month == 1 and mon == 12 else 0))
                    m_date = datetime.date(yr, mon, day)
                except Exception:
                    pass
            games.append((int(m.get("f", 0)), m_date, m_date.strftime("%Y-%m-%d"), "", m.get("h", ""), m.get("a", ""), m.get("ko") or "14:00"))
        r_obj["actual_results"] = fetch_actual_results_for_round(m_rid.group(1), games, stats, now_jst, r_obj.get("actual_results", {}))


def get_club_stats_by_league():
    league_rows, totals, seen = {"J1": [], "J2": [], "J3": []}, {"J1": [0, 0], "J2": [0, 0], "J3": [0, 0]}, set()
    for url, div in [("https://www.jleague.jp/standings/j1/", "J1"), ("https://www.jleague.jp/standings/j2/", "J2"), ("https://www.jleague.jp/standings/j3/", "J3")]:
        html = fetch_url(url)
        if not html:
            continue
        for tr in BeautifulSoup(html, "html.parser").find_all("tr"):
            cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
            nums = [int(x) for x in cells if re.fullmatch(r"-?\d+", x)]
            txts = [x for x in cells if len(x) >= 2 and not re.fullmatch(r"-?\d+", x)]
            if len(nums) >= 8 and txts:
                t = norm_team(txts[0])
                if t in seen:
                    continue
                seen.add(t)
                rk, pts, pl, w, d, l, gf, ga = nums[0], nums[1], max(1, nums[2]), nums[3], nums[4], nums[5], nums[6], nums[7]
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
    eff_ko = ko_str or "14:00"
    try:
        kh, km = [int(x) for x in eff_ko.split(":")]
    except Exception:
        kh, km = 14, 0
    ko_dt = datetime.datetime(m_date.year, m_date.month, m_date.day, kh, km, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))
    if live_confirmed or (ko_dt - now_jst).total_seconds() / 60.0 <= 125:
        return True, "✓スタメン発表済({}KO | {})".format(eff_ko, "公式確認" if live_confirmed else "発表時刻経過")
    return False, "⏳スタメン未発表({}KO)".format(eff_ko)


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


def infer_lambda_from_market(mkt_v, base_total=2.70):
    if not mkt_v or len(mkt_v) != 3:
        return 1.40, 1.20
    s = max(1.0, sum(mkt_v))
    w1, w2 = max(0.05, mkt_v[0] / s) ** 0.75, max(0.05, mkt_v[2] / s) ** 0.75
    ratio = w1 / max(0.05, w1 + w2)
    return round(max(0.45, min(2.85, base_total * (0.20 + 0.60 * ratio))), 2), round(max(0.40, min(2.70, base_total * (0.80 - 0.60 * ratio))), 2)


def build_round_predictions(official_games, stats, home_adv, r_num, deadline, mkt_votes, actuals, jleague_info, now_jst, g3_frames, recent_dates, verified_cnt):
    wds, udates = ["月", "火", "水", "木", "金", "土", "日"], []
    for g in sorted(official_games, key=lambda x: x[1]):
        d = g[3].split(" ")[0]
        if d not in udates:
            udates.append(d)
    d_label = "・".join(udates[:2])
    eff_home = max(1.04, min(1.14, float(home_adv)))
    away_adv = round(2.00 - eff_home, 3)
    is_overseas = sum(1 for g in official_games if g[4] in stats and g[5] in stats) < len(official_games) / 2.0

    matches = []
    for g in official_games:
        f_idx, m_date, iso_d, _, hn, an = g[0], g[1], g[2], g[3], g[4], g[5]
        jl = (jleague_info or {}).get((hn, an), {})
        ko_str = jl.get("ko") or (g[6] if len(g) > 6 and g[6] else "14:00")
        ds_fixed = "{}月{}日({}) {}".format(m_date.month, m_date.day, wds[m_date.weekday()], ko_str)
        mkt_v, risk_tags = mkt_votes.get(f_idx), []
        v_is_official = bool(mkt_v)

        if hn in stats and an in stats:
            hs, as_ = stats[hn], stats[an]
            l_avg = (hs["l_avg"] + as_["l_avg"]) / 2.0
            tv = {"J1": 1.00, "J2": 0.88, "J3": 0.78}
            tr = tv.get(hs["div"], 1.00) / max(0.5, tv.get(as_["div"], 1.00))
            w_mult, w_label = check_weather(hn, iso_d)
            t_mult, t_tag = calc_travel_penalty(hn, an)
            is_ann, lu_tag = evaluate_lineup_status(m_date, ko_str, now_jst, bool(jl.get("announced", False)))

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
            is_ann, lu_tag = evaluate_lineup_status(m_date, ko_str, now_jst, False)
            h_lam, a_lam = infer_lambda_from_market(mkt_v, 2.70)
            risk_tags.append("海外戦")
            ana = "[{} | 海外対象試合 | {}] 市場デバイアス較正モデル適用".format(ds_fixed, lu_tag)

        matches.append({
            "f": f_idx, "grp": "A" if f_idx <= 5 else ("B" if f_idx <= 10 else "C"),
            "h": hn, "a": an, "v": mkt_v if v_is_official else calc_vote_league_dc(h_lam, a_lam, pair_dr),
            "v_is_official": v_is_official, "ko": ko_str, "lineup_confirmed": is_ann,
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
    if pin and "__INJECTED_PIN_HASH__" in html:
        html = html.replace("__INJECTED_PIN_HASH__", hashlib.sha256(pin.encode("utf-8")).hexdigest())
    rep = "<!-- EMBEDDED_DATA_START -->\n  <script id=\"embedded-toto-data\">window.__EMBEDDED_TOTO_DATA__ = " + json.dumps(out_data, ensure_ascii=False) + ";</script>\n  <!-- EMBEDDED_DATA_END -->"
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
    fallback_rk = ""

    for (rid, r_num, deadline, games, g3_frames, min_d, max_d, verified_cnt) in official_rounds:
        prev_actuals = {}
        for old_k, old_v in list(rounds.items()):
            if old_k.startswith(r_num) and isinstance(old_v, dict):
                prev_actuals.update(old_v.get("actual_results", {}))
                del rounds[old_k]

        is_ov = sum(1 for g in games if g[4] in st and g[5] in st) < len(games) / 2.0
        mkt = get_official_vote_rates(rid, is_overseas=is_ov, is_mini_only=(len(games) == 5))
        jl = fetch_jleague_live_schedule_and_lineups(games, st, now_jst)
        rd = fetch_recent_match_dates(games, st)
        act = fetch_actual_results_for_round(rid, games, st, now_jst, prev_actuals)

        rk, obj = build_round_predictions(games, st, DEFAULT_HOME_ADV, r_num, deadline, mkt, act, jl, now_jst, g3_frames, rd, verified_cnt)
        rounds[rk] = obj
        if not fallback_rk:
            fallback_rk = rk
        dl_dt = parse_deadline_dt(deadline)
        if dl_dt and dl_dt > now_jst:
            upcoming_by_deadline.append((dl_dt, rk))
        elif max_d >= today:
            upcoming_by_deadline.append((datetime.datetime(max_d.year, max_d.month, max_d.day, 23, 59, tzinfo=datetime.timezone(datetime.timedelta(hours=9))), rk))

    update_existing_rounds_actual_results(rounds, st, now_jst)
    sorted_keys = sorted(rounds.keys(), key=lambda k: int(re.search(r"第(\d{4})回", k).group(1)) if re.search(r"第(\d{4})回", k) else 9999)
    rounds = {k: rounds[k] for k in sorted_keys}

    upcoming_by_deadline.sort(key=lambda x: x[0])
    cur_rk = upcoming_by_deadline[0][1] if upcoming_by_deadline else (fallback_rk or existing.get("current_round", ""))
    if cur_rk not in rounds and sorted_keys:
        cur_rk = sorted_keys[0]

    out_data = {
        "current_round": cur_rk,
        "last_updated": now_jst.strftime("%Y-%m-%d %H:%M JST"),
        "model_params": {"home_adv": DEFAULT_HOME_ADV, "version": "v6_5_results_fixed"},
        "club_stats": st,
        "rounds": rounds
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(out_data, f, ensure_ascii=False, indent=2)
    embed_data_into_html(out_data)


if __name__ == "__main__":
    main()
