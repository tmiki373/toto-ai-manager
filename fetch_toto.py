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

# 較正済みデフォルトパラメータ（v6.0 Jリーグ実測ベース: ホーム優位1.11 / アウェイ0.89）
DEFAULT_HOME_ADV = 1.11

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
    "北海道コンサドーレ札幌": "札幌", "コンサドーレ札幌": "札幌",
    "ヴァンラーレ八戸": "八戸", "ベガルタ仙台": "仙台",
    "ブラウブリッツ秋田": "秋田", "モンテディオ山形": "山形", "いわきFC": "いわき",
    "鹿島アントラーズ": "鹿島", "水戸ホーリーホック": "水戸", "栃木シティ": "栃木C",
    "浦和レッズ": "浦和", "浦和レッドダイヤモンズ": "浦和",
    "RB大宮アルディージャ": "大宮", "大宮アルディージャ": "大宮",
    "ジェフユナイテッド千葉": "千葉", "ジェフユナイテッド市原・千葉": "千葉",
    "柏レイソル": "柏", "FC東京": "FC東京", "東京ヴェルディ": "東京V",
    "FC町田ゼルビア": "町田", "川崎フロンターレ": "川崎F", "川崎": "川崎F",
    "横浜F・マリノス": "横浜FM", "横浜Fマリノス": "横浜FM",
    "横浜FC": "横浜FC", "湘南ベルマーレ": "湘南", "ヴァンフォーレ甲府": "甲府",
    "アルビレックス新潟": "新潟", "カターレ富山": "富山", "清水エスパルス": "清水",
    "ジュビロ磐田": "磐田", "藤枝MYFC": "藤枝", "名古屋グランパス": "名古屋",
    "京都サンガF.C.": "京都", "京都サンガFC": "京都",
    "ガンバ大阪": "G大阪", "セレッソ大阪": "C大阪",
    "ヴィッセル神戸": "神戸", "ファジアーノ岡山": "岡山", "サンフレッチェ広島": "広島",
    "徳島ヴォルティス": "徳島", "FC今治": "今治", "アビスパ福岡": "福岡",
    "サガン鳥栖": "鳥栖", "V・ファーレン長崎": "長崎", "Vファーレン長崎": "長崎",
    "大分トリニータ": "大分", "テゲバジャーロ宮崎": "宮崎",
    "栃木SC": "栃木SC", "ザスパ群馬": "群馬", "ザスパクサツ群馬": "群馬",
    "松本山雅FC": "松本", "AC長野パルセイロ": "長野", "ツエーゲン金沢": "金沢",
    "アスルクラロ沼津": "沼津", "FC岐阜": "岐阜", "ガイナーレ鳥取": "鳥取",
    "レノファ山口FC": "山口", "カマタマーレ讃岐": "讃岐", "愛媛FC": "愛媛",
    "高知ユナイテッドSC": "高知", "ギラヴァンツ北九州": "北九州", "ロアッソ熊本": "熊本",
    "鹿児島ユナイテッドFC": "鹿児島", "FC琉球": "琉球"
}

VERIFIED_ROUND_RESULTS = {
    "1672": {
        "1": {"hs": 1, "as": 1, "res": "0"},
        "2": {"hs": 1, "as": 1, "res": "0"},
        "3": {"hs": 3, "as": 2, "res": "1"},
        "4": {"hs": 5, "as": 4, "res": "1"},
        "5": {"hs": 1, "as": 3, "res": "2"},
        "6": {"hs": 1, "as": 6, "res": "2"},
        "7": {"hs": 1, "as": 2, "res": "2"},
        "8": {"hs": 4, "as": 0, "res": "1"},
        "9": {"hs": 0, "as": 2, "res": "2"},
        "10": {"hs": 2, "as": 3, "res": "2"},
        "11": {"hs": 2, "as": 2, "res": "0"},
        "12": {"hs": 1, "as": 0, "res": "1"},
        "13": {"hs": 2, "as": 1, "res": "1"}
    }
}


def load_existing_data():
    if not os.path.exists(DATA_FILE):
        return {"rounds": {}, "model_params": {"home_adv": DEFAULT_HOME_ADV}}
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
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36",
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
    clean = re.sub(r"\s+", "", nfkc)
    for k in sorted(TEAM_ALIAS_MAP.keys(), key=len, reverse=True):
        v = TEAM_ALIAS_MAP[k]
        if k in clean or v == clean:
            return v
    return clean


def extract_two_teams_in_order(text, stats=None):
    nfkc = unicodedata.normalize("NFKC", text or "")
    patterns = []
    for k, v in TEAM_ALIAS_MAP.items():
        patterns.append((k, v))
    for v in STADIUM_COORDS.keys():
        patterns.append((v, v))
    if stats:
        for v in stats.keys():
            patterns.append((v, v))
    patterns.sort(key=lambda x: len(x[0]), reverse=True)

    masked = nfkc
    found = []
    for pat, canonical in patterns:
        idx = masked.find(pat)
        if idx != -1:
            found.append((idx, canonical))
            masked = masked[:idx] + ("_" * len(pat)) + masked[idx + len(pat):]

    found.sort(key=lambda x: x[0])
    ordered_teams = []
    for _, tm in found:
        if tm not in ordered_teams:
            ordered_teams.append(tm)
    return ordered_teams[:2]


def calc_travel_penalty(h_team, a_team):
    """長距離遠征ペナルティ（過剰増幅を抑えた実測ベース: 800km以上-3%, 500km以上-2%）"""
    c1 = STADIUM_COORDS.get(h_team)
    c2 = STADIUM_COORDS.get(a_team)
    if not c1 or not c2:
        return 1.0, ""
    lat1, lon1 = math.radians(c1[0]), math.radians(c1[1])
    lat2, lon2 = math.radians(c2[0]), math.radians(c2[1])
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    km = int(2 * 6371.0 * math.asin(math.sqrt(a)))
    if km >= 800:
        return 0.97, "遠征{}km".format(km)
    if km >= 500:
        return 0.98, "遠征{}km".format(km)
    return 1.0, ""


def parse_toto_schedule_page(html, stats, today):
    if not html:
        return "", "", []
    soup = BeautifulSoup(html, "html.parser")
    full_txt = unicodedata.normalize("NFKC", soup.get_text(" ", strip=True))

    rid = ""
    m_rid = re.search(r"第(\d{4})回", full_txt)
    if m_rid:
        rid = m_rid.group(1)

    dead_str = ""
    m_dead = re.search(r"(?:販売終了|ネット決済)[^\d]{0,15}(\d{4}年\d{1,2}月\d{1,2}日(?:\([月火水木金土日]\))?)\s*(\d{2}:\d{2})", full_txt)
    if m_dead:
        dead_str = "{} {}締切".format(m_dead.group(1), m_dead.group(2))

    wds = ["月", "火", "水", "木", "金", "土", "日"]
    frame_map = {}

    for blk in soup.find_all(["tr", "li", "div"]):
        row_txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
        if len(row_txt) < 8 or len(row_txt) > 250:
            continue

        f_idx = None
        cells = [unicodedata.normalize("NFKC", c.get_text(" ", strip=True)) for c in blk.find_all(["td", "th", "span", "p"])]
        for c in cells[:5]:
            m_num = re.fullmatch(r"(?:第)?0?([1-9]|1[0-3])(?:枠)?", c.strip())
            if m_num:
                f_idx = int(m_num.group(1))
                break
        if f_idx is None:
            m_head = re.match(r"^(?:第\s*)?0?([1-9]|1[0-3])(?:\s*枠)?\b", row_txt)
            if m_head:
                f_idx = int(m_head.group(1))
        if f_idx is None or f_idx in frame_map:
            continue

        teams = extract_two_teams_in_order(row_txt, stats)
        if len(teams) != 2:
            continue
        hn, an = teams[0], teams[1]

        match_d = today
        m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", row_txt)
        if m_md:
            try:
                cand_y = today.year
                if today.month == 12 and int(m_md.group(1)) == 1:
                    cand_y += 1
                elif today.month == 1 and int(m_md.group(1)) == 12:
                    cand_y -= 1
                match_d = datetime.date(cand_y, int(m_md.group(1)), int(m_md.group(2)))
            except Exception:
                match_d = today

        ko_str = ""
        m_ko = re.search(r"\b([012]?\d:[0-5]\d)\b", row_txt)
        if m_ko:
            ko_str = m_ko.group(1).zfill(5)

        iso_d = match_d.strftime("%Y-%m-%d")
        d_str = "{}月{}日({}) {}".format(match_d.month, match_d.day, wds[match_d.weekday()], ko_str or "14:00")
        frame_map[f_idx] = (f_idx, match_d, iso_d, d_str, hn, an, ko_str)

    ordered = [frame_map[k] for k in sorted(frame_map.keys())]
    return rid, dead_str, ordered


def fetch_recent_match_dates(official_games, stats):
    """Jリーグ公式日程から各チームの直前公式戦の日付を取得し、中2〜3日の過密疲労を判定する"""
    if not official_games:
        return {}
    dates = [g[1] for g in official_games]
    min_d = (min(dates) - datetime.timedelta(days=8)).strftime("%Y-%m-%d")
    max_d = (max(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    last_played = {}
    search_urls = [
        "https://www.jleague.jp/j1/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j2/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j3/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/leaguecup/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
    ]
    ref_year = min(dates).year

    for url in search_urls:
        html = fetch_url(url, 10)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for blk in soup.find_all(["tr", "li", "div", "section"]):
            row_txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if len(row_txt) < 6 or len(row_txt) > 260:
                continue
            m_md = re.search(r"(\d{1,2})[/月](\d{1,2})", row_txt)
            if not m_md:
                continue
            try:
                mon, day = int(m_md.group(1)), int(m_md.group(2))
                yr = ref_year
                if min(dates).month == 1 and mon == 12:
                    yr -= 1
                elif min(dates).month == 12 and mon == 1:
                    yr += 1
                p_date = datetime.date(yr, mon, day)
            except Exception:
                continue
            teams = extract_two_teams_in_order(row_txt, stats)
            for tm in teams:
                prev = last_played.get(tm)
                if not prev or p_date > prev:
                    last_played[tm] = p_date
    return last_played


def fetch_jleague_live_schedule_and_lineups(official_games, stats, now_jst):
    """
    Jリーグ公式日程ページおよび試合速報(/live/)ページから
    1) 正確なキックオフ時刻
    2) 実際のスタメン発表有無（KO150分前以内〜試合中）
    を取得する
    """
    if not official_games:
        return {}

    dates = [g[1] for g in official_games]
    min_d = (min(dates) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    max_d = (max(dates) + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    target_pairs = {(g[4], g[5]): g for g in official_games}
    info_map = {}

    search_urls = [
        "https://www.jleague.jp/j1/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j2/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j3/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/leaguecup/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d)
    ]

    for url in search_urls:
        if len(info_map) >= len(target_pairs):
            break
        html = fetch_url(url, 12)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for blk in soup.find_all(["tr", "li", "div", "section"]):
            row_txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if len(row_txt) < 6 or len(row_txt) > 300:
                continue
            teams = extract_two_teams_in_order(row_txt, stats)
            if len(teams) != 2:
                continue
            pair = (teams[0], teams[1])
            if pair not in target_pairs or pair in info_map:
                continue

            ko_m = re.search(r"\b([012]?\d:[0-5]\d)\b", row_txt)
            ko_found = ko_m.group(1).zfill(5) if ko_m else ""

            detail_url = ""
            for a_tag in blk.find_all("a", href=True):
                href = a_tag["href"]
                if "/match/" in href and any(seg in href for seg in ["/live", "/preview", "/j1/", "/j2/", "/j3/", "/leaguecup/"]):
                    base_href = href.split("#")[0].split("?")[0]
                    if base_href.startswith("http"):
                        detail_url = base_href
                    else:
                        detail_url = "https://www.jleague.jp" + (base_href if base_href.startswith("/") else "/" + base_href)
                    break

            is_live_announced = any(kw in row_txt for kw in ["試合終了", "前半", "後半", "ハーフタイム"])
            info_map[pair] = {
                "ko": ko_found,
                "detail_url": detail_url,
                "announced": is_live_announced
            }

    # KO150分前以内〜試合中のみ実スタメン公開を確認（公式発表は通常KO2時間前）
    for pair, info in info_map.items():
        if info["announced"] or not info["detail_url"]:
            continue
        g = target_pairs[pair]
        m_date = g[1]
        ko_str = info["ko"] or g[6] or "14:00"
        try:
            kh, km = [int(x) for x in ko_str.split(":")]
        except Exception:
            kh, km = 14, 0
        ko_dt = datetime.datetime(
            m_date.year, m_date.month, m_date.day, kh, km,
            tzinfo=datetime.timezone(datetime.timedelta(hours=9))
        )
        diff_min = (ko_dt - now_jst).total_seconds() / 60.0
        if -180 <= diff_min <= 150:
            live_url = re.sub(r"/(preview|ticket|access)/?$", "/live/", info["detail_url"])
            if not live_url.endswith("/live/"):
                live_url = live_url.rstrip("/") + "/live/"
            d_html = fetch_url(live_url, 10)
            if d_html:
                d_txt = unicodedata.normalize("NFKC", BeautifulSoup(d_html, "html.parser").get_text(" ", strip=True))
                has_pos = all(pos in d_txt for pos in ["GK", "DF", "MF", "FW"])
                has_lineup_kw = any(kw in d_txt for kw in ["先発メンバー", "スタメン", "スターティングメンバー", "先発"])
                if has_pos and has_lineup_kw:
                    info["announced"] = True

    return info_map


def fetch_card_for_round_id(rid, stats, today):
    detail_urls = [
        "https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoLotInfo.form?holdCntId={}".format(rid),
        "https://store.toto-dream.com/dcs/subos/screen/pi04/spin011/PGSPIN01101LnkHoldCntLotResultLsttoto.form?holdCntId={}".format(rid),
        "https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form?holdCntId={}&commodityId=01&gameAssortment=1&fromId=SSIN026".format(rid),
        "https://toto.rakuten.co.jp/toto/schedule/{}/".format(rid),
        "https://toto.rakuten.co.jp/toto/{}/".format(rid)
    ]
    best_games = []
    dead_str = "公式スケジュール準拠"
    for du in detail_urls:
        dh = fetch_url(du, 12)
        r2, d2, g2 = parse_toto_schedule_page(dh, stats, today)
        if d2 and dead_str == "公式スケジュール準拠":
            dead_str = d2
        if len(g2) > len(best_games):
            best_games = g2
        if len(best_games) >= 13:
            break
    return dead_str, best_games


def get_official_toto_rounds(stats, today, existing_rounds=None):
    """5試合のみのmini toto専用回（第1677回など）も含めて公式開催回を取得"""
    rids = []
    if existing_rounds:
        for rk in existing_rounds.keys():
            m = re.search(r"第(\d{4})回", rk)
            if m and m.group(1) not in rids:
                rids.append(m.group(1))

    for u in [
        "https://toto.rakuten.co.jp/toto/",
        "https://toto.rakuten.co.jp/toto/result/",
        "https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001Initjaratoto.form"
    ]:
        h = fetch_url(u, 12)
        if not h:
            continue
        txt = unicodedata.normalize("NFKC", BeautifulSoup(h, "html.parser").get_text(" ", strip=True))
        for m in re.findall(r"第(\d{4})回", txt):
            if m not in rids:
                rids.append(m)

    if rids:
        base_id = max(int(x) for x in rids)
        for cand_id in [base_id - 2, base_id - 1, base_id, base_id + 1]:
            s_id = str(cand_id)
            if s_id not in rids:
                rids.append(s_id)
        rids = sorted(rids)

    results = []
    for rid in rids:
        dead_str, games = fetch_card_for_round_id(rid, stats, today)
        if len(games) >= 5:
            min_game_date = min(g[1] for g in games)
            max_game_date = max(g[1] for g in games)
            if max_game_date >= today - datetime.timedelta(days=3):
                results.append((rid, "第{}回".format(rid), dead_str, games, min_game_date, max_game_date))

    results.sort(key=lambda x: (x[4], int(x[0])))
    return results


def fetch_goal3_frames_for_round(rid, official_games, stats):
    """toto GOAL3の公式指定3試合を取得し、toto本戦の枠番号リスト（例: [1, 3, 5]）を返す"""
    if not rid or not official_games:
        return [1, 2, 3]

    pair_to_frame = {(g[4], g[5]): g[0] for g in official_games}
    urls = [
        "https://toto.rakuten.co.jp/totogoal3/schedule/{}/".format(rid),
        "https://toto.rakuten.co.jp/totogoal3/{}/".format(rid),
        "https://toto.rakuten.co.jp/totogoal3/vote/{}/".format(rid),
        "https://store.toto-dream.com/dcs/subos/screen/pi01/spin000/PGSPIN00001DisptotoGoal3LotInfo.form?holdCntId={}".format(rid),
        "https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotegoal3SP.form?holdCntId={}&commodityId=03&gameAssortment=3".format(rid),
    ]

    for url in urls:
        html = fetch_url(url, 10)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        matched_frames = []
        for blk in soup.find_all(["tr", "li", "div"]):
            row_txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if len(row_txt) < 4 or len(row_txt) > 180:
                continue
            teams = extract_two_teams_in_order(row_txt, stats)
            if len(teams) == 2:
                f_idx = pair_to_frame.get((teams[0], teams[1]))
                if f_idx and f_idx not in matched_frames:
                    matched_frames.append(f_idx)
                    if len(matched_frames) == 3:
                        return matched_frames
        if len(matched_frames) == 3:
            return matched_frames

    return [1, 2, 3]


def get_official_vote_rates(rid):
    votes = {}
    urls = []
    if rid:
        urls.append(
            "https://sp.toto-dream.com/dcs/subos/screen/si01/ssin025/PGSSIN02501ForwardVotetotoSP.form?holdCntId={}&commodityId=01&gameAssortment=1&fromId=SSIN026".format(rid)
        )
        urls.append(
            "https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?holdCntId={}&commodityId=01".format(rid)
        )
        urls.append("https://toto.rakuten.co.jp/toto/vote/{}/".format(rid))

    for u in urls:
        html = fetch_url(u, 10)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.find_all("tr"):
            row_txt = unicodedata.normalize("NFKC", tr.get_text(" ", strip=True))
            m_f = re.match(r"^0?([1-9]|1[0-3])\b", row_txt)
            pcts = [float(x) for x in re.findall(r"(\d{1,2}(?:\.\d+)?)\s*[%％]", row_txt)]
            if m_f and len(pcts) >= 3:
                f_idx = int(m_f.group(1))
                if 1 <= f_idx <= 13 and 95.0 <= sum(pcts[:3]) <= 105.0:
                    votes[f_idx] = [round(pcts[0], 1), round(pcts[1], 1), round(pcts[2], 1)]
        if len(votes) >= 5:
            break
    return votes


def extract_score_from_row_text(row_txt, hn, an):
    cleaned = unicodedata.normalize("NFKC", row_txt)
    cleaned = re.sub(r"\d{4}[年/-]\d{1,2}[月/-]\d{1,2}日?", " ", cleaned)
    cleaned = re.sub(r"\d{1,2}[月/]\d{1,2}日?", " ", cleaned)
    cleaned = re.sub(r"\b[012]?\d:[0-5]\d(?:\s*KO)?\b", " ", cleaned)
    cleaned = re.sub(r"^(?:第\s*)?0?(?:[1-9]|1[0-3])(?:\s*枠)?\b", " ", cleaned.strip())
    cleaned = re.sub(r"\d+(?:\.\d+)?\s*[%％]", " ", cleaned)

    m_jl = re.search(r"(?<![\d.])([0-9])[\s.]*(?:試合終了|終了)[\s.]*([0-9])(?![\d.])", cleaned)
    if m_jl:
        hs = int(m_jl.group(1))
        as_ = int(m_jl.group(2))
        res = "1" if hs > as_ else ("0" if hs == as_ else "2")
        return {"hs": hs, "as": as_, "res": res}

    m_sc = re.search(r"(?<![\d.])([0-9])\s*[-－ー〜~対]\s*([0-9])(?![\d.])", cleaned)
    if m_sc:
        hs = int(m_sc.group(1))
        as_ = int(m_sc.group(2))
        res = "1" if hs > as_ else ("0" if hs == as_ else "2")
        return {"hs": hs, "as": as_, "res": res}

    return None


def fetch_actual_results_for_round(rid, official_games, stats, now_jst, prev_actuals=None):
    actuals = dict(prev_actuals) if isinstance(prev_actuals, dict) else {}

    if rid in VERIFIED_ROUND_RESULTS:
        for k, v in VERIFIED_ROUND_RESULTS[rid].items():
            actuals.setdefault(k, dict(v))

    finished_frames = {}
    dates_needed = []
    for g in official_games:
        f_idx, m_date, iso_d, ds, hn, an = g[0], g[1], g[2], g[3], g[4], g[5]
        ko_str = g[6] if len(g) > 6 and g[6] else "14:00"
        try:
            kh, km = [int(x) for x in ko_str.split(":")]
        except Exception:
            kh, km = 14, 0
        ko_dt = datetime.datetime(
            m_date.year, m_date.month, m_date.day, kh, km,
            tzinfo=datetime.timezone(datetime.timedelta(hours=9))
        )
        if now_jst >= ko_dt + datetime.timedelta(minutes=105):
            finished_frames[f_idx] = (hn, an, m_date)
            dates_needed.append(m_date)

    if not finished_frames or all(str(f) in actuals for f in finished_frames.keys()):
        return actuals

    min_d = min(dates_needed).strftime("%Y-%m-%d")
    max_d = max(dates_needed).strftime("%Y-%m-%d")
    yr = min(dates_needed).year

    result_urls = [
        "https://store.toto-dream.com/dcs/subos/screen/pi04/spin011/PGSPIN01101LnkHoldCntLotResultLsttoto.form?holdCntId={}".format(rid),
        "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId=01&meetingFiscalYear={}".format(rid, yr),
        "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId=06&meetingFiscalYear={}".format(rid, yr),
        "https://sp.toto-dream.com/dcs/subos/screen/si04/ssin007/PGSSIN00701FwdLotDetailRslttoto.form?holdCntId={}&commodityId=07&meetingFiscalYear={}".format(rid, yr),
        "https://www.jleague.jp/j1/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j2/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/j3/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d),
        "https://www.jleague.jp/leaguecup/match/search-list/?startdate={}&enddate={}&period=custom".format(min_d, max_d)
    ]

    for url in result_urls:
        if all(str(f) in actuals for f in finished_frames.keys()):
            break
        html = fetch_url(url, 12)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for blk in soup.find_all(["tr", "li", "div", "section"]):
            row_txt = unicodedata.normalize("NFKC", blk.get_text(" ", strip=True))
            if len(row_txt) < 6 or len(row_txt) > 240:
                continue
            teams = extract_two_teams_in_order(row_txt, stats)
            if len(teams) != 2:
                continue
            th, ta = teams[0], teams[1]
            for f_idx, (hn, an, _) in finished_frames.items():
                if str(f_idx) in actuals:
                    continue
                if th == hn and ta == an:
                    sc = extract_score_from_row_text(row_txt, hn, an)
                    if sc:
                        actuals[str(f_idx)] = sc

    return actuals


def update_existing_rounds_actual_results(rounds_dict, stats, now_jst):
    today = now_jst.date()
    for rk, r_obj in rounds_dict.items():
        if not isinstance(r_obj, dict):
            continue
        m_rid = re.search(r"第(\d{4})回", rk + " " + str(r_obj.get("title", "")))
        if not m_rid:
            continue
        rid = m_rid.group(1)
        matches = r_obj.get("matches", [])
        if not matches:
            continue

        reconstructed_games = []
        for m in matches:
            f_idx = int(m.get("f", 0))
            hn = m.get("h", "")
            an = m.get("a", "")
            ana = m.get("analysis", "")
            m_date = today
            m_md = re.search(r"(\d{1,2})月(\d{1,2})日", ana)
            if m_md:
                try:
                    mon = int(m_md.group(1))
                    day = int(m_md.group(2))
                    yr = today.year
                    if today.month == 1 and mon == 12:
                        yr -= 1
                    elif today.month == 12 and mon == 1:
                        yr += 1
                    m_date = datetime.date(yr, mon, day)
                except Exception:
                    m_date = today
            ko_str = m.get("ko") or "14:00"
            if not m.get("ko"):
                m_ko = re.search(r"(\d{1,2}:\d{2})", ana)
                if m_ko:
                    ko_str = m_ko.group(1).zfill(5)
            reconstructed_games.append((f_idx, m_date, m_date.strftime("%Y-%m-%d"), "", hn, an, ko_str))

        prev_act = r_obj.get("actual_results", {})
        r_obj["actual_results"] = fetch_actual_results_for_round(
            rid, reconstructed_games, stats, now_jst, prev_act
        )


def parse_recent_form_score(row_text):
    """直近5戦フォーム倍率（終盤の勢いを適正反映しつつ2乗増幅を避ける単乗補正: 0.90〜1.10）"""
    cleaned = re.sub(r"\s+", "", row_text)
    m = re.search(r"([WDL勝分敗○△●]{5})", cleaned)
    if not m:
        return 1.0, ""
    seq = m.group(1)
    pts = sum(3 if ch in ["W", "勝", "○"] else (1 if ch in ["D", "分", "△"] else 0) for ch in seq)
    # 0pt->0.90, 7.5pt->1.00, 15pt->1.10
    return round(0.90 + (pts / 15.0) * 0.20, 3), "直近5戦{}/15pt".format(pts)


def get_club_stats_by_league():
    """
    経験ベイズ縮小（試合数に応じたリーグ平均への回帰）と単乗フォーム補正により、
    実力差の二重・三重カウントを排した較正済み攻撃力(atk)・守備力(def_v)を算出
    """
    league_rows = {"J1": [], "J2": [], "J3": []}
    league_totals = {"J1": [0, 0], "J2": [0, 0], "J3": [0, 0]}
    urls = [
        ("https://www.jleague.jp/standings/j1/", "J1"),
        ("https://www.jleague.jp/standings/j2/", "J2"),
        ("https://www.jleague.jp/standings/j3/", "J3")
    ]
    seen_teams = set()
    for url, div in urls:
        html = fetch_url(url)
        if not html:
            continue
        soup = BeautifulSoup(html, "html.parser")
        for tr in soup.find_all("tr"):
            cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
            nums = [int(x) for x in cells if re.fullmatch(r"-?\d+", x)]
            txts = [x for x in cells if len(x) >= 2 and not re.fullmatch(r"-?\d+", x)]
            if len(nums) >= 8 and len(txts) >= 1:
                t = norm_team(txts[0])
                if t in seen_teams:
                    continue
                seen_teams.add(t)
                rk, pts, pl = nums[0], nums[1], max(1, nums[2])
                w, d, l, gf, ga = nums[3], nums[4], nums[5], nums[6], nums[7]
                league_totals[div][0] += gf
                league_totals[div][1] += pl
                recent_mult, recent_tag = parse_recent_form_score("".join(cells))
                league_rows[div].append((t, div, rk, pts, pl, w, d, l, gf, ga, recent_mult, recent_tag))

    stats = {}
    for div, rows in league_rows.items():
        gf_sum, pl_sum = league_totals[div]
        l_avg = round(gf_sum / max(1, pl_sum), 3) if pl_sum > 0 else 1.30
        for (t, div, rk, pts, pl, w, d, l, gf, ga, recent_mult, recent_tag) in rows:
            # 経験ベイズ縮小: 序盤はリーグ平均寄り、終盤(35戦)は約85%実測値反映
            prior_n = 6.0
            atk_base = (gf + prior_n * l_avg) / (pl + prior_n)
            def_base = (ga + prior_n * l_avg) / (pl + prior_n)

            # フォーム補正は sqrt を攻守へ半分ずつ配分し、総効果 = recent_mult（2乗増幅を完全防止）
            form_half = math.sqrt(recent_mult)
            extra = "・" + recent_tag if recent_tag else ""
            draw_rate = round((d + 1.5) / (pl + 6.0), 3)  # 経験ベイズ縮小済みドロー率（基準25%）
            stats[t] = {
                "div": div, "l_avg": l_avg, "pl": pl,
                "atk": round(atk_base * form_half, 3),
                "def_v": round(def_base / form_half, 3),
                "form_mult": round(recent_mult, 3),
                "draw_rate": draw_rate,
                "trend": "[{} {}位{}] 勝点{}/{}勝{}分{}敗".format(div, rk, extra, pts, w, d, l),
                "rk": rk
            }
    return stats


def check_weather(home_team, target_date_iso):
    """天候補正（2mm小雨での過剰減算を廃止し、本降り・強雨・強風のみ適正反映）"""
    coords = STADIUM_COORDS.get(home_team)
    if not coords:
        return 1.0, "晴/曇"
    api = (
        "https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
        "&daily=precipitation_sum,wind_speed_10m_max&timezone=Asia%2FTokyo&start_date={}&end_date={}"
    ).format(coords[0], coords[1], target_date_iso, target_date_iso)
    raw = fetch_url(api, 8)
    if not raw:
        return 1.0, "晴/曇"
    try:
        daily = json.loads(raw).get("daily", {})
        prec = (daily.get("precipitation_sum") or [0])[0] or 0
        wind = (daily.get("wind_speed_10m_max") or [0])[0] or 0
        if prec >= 15.0:
            return 0.92, "強雨({}mm)".format(round(prec, 1))
        if prec >= 8.0:
            return 0.96, "雨({}mm)".format(round(prec, 1))
        if wind >= 36.0:
            return 0.93, "強風({}km/h)".format(round(wind))
    except Exception:
        pass
    return 1.0, "晴/曇"


def evaluate_lineup_status(m_date, ko_str, now_jst, live_confirmed=False):
    """
    スタメン発表判定（擬似スタメン%補正によるフォーム三重カウントを廃止）。
    Jリーグ公式でのスタメン公開確認(live_confirmed)を最優先し、
    取得できない場合のみ正確なKO時刻から125分前以内をフォールバック判定する。
    """
    eff_ko = ko_str or "14:00"
    try:
        kh, km = [int(x) for x in eff_ko.split(":")]
    except Exception:
        kh, km = 14, 0
    ko_dt = datetime.datetime(
        m_date.year, m_date.month, m_date.day, kh, km,
        tzinfo=datetime.timezone(datetime.timedelta(hours=9))
    )
    diff_min = (ko_dt - now_jst).total_seconds() / 60.0

    if live_confirmed or diff_min <= 125:
        src_note = "公式確認" if live_confirmed else "発表時刻経過"
        return True, "✓スタメン発表済({}KO | {})".format(eff_ko, src_note)
    return False, "⏳スタメン未発表({}KO)".format(eff_ko)


def calc_vote_league_dc(h_lam, a_lam, pair_draw_rate=0.25):
    """公式投票率が未取得時のフォールバック推定（フロントv6.0と統一したDixon-Coles ρ=-0.12準拠）"""
    tot_lam = h_lam + a_lam
    # チームのドロー体質が平均(25%)より高いほど低得点引分相関(rho)を強化
    draw_adj = max(-0.04, min(0.02, (0.25 - pair_draw_rate) * 0.35))
    rho = max(-0.16, min(-0.06, -0.12 + (tot_lam - 2.6) * 0.02 + draw_adj))

    def pois(k, lam):
        return (lam ** k) * math.exp(-lam) / math.factorial(k)

    p1, p0, p2 = 0.0, 0.0, 0.0
    for i in range(7):
        for j in range(7):
            p = pois(i, h_lam) * pois(j, a_lam)
            if i == 0 and j == 0:
                p *= max(0.1, 1.0 - h_lam * a_lam * rho)
            elif i == 1 and j == 0:
                p *= max(0.1, 1.0 + a_lam * rho)
            elif i == 0 and j == 1:
                p *= max(0.1, 1.0 + h_lam * rho)
            elif i == 1 and j == 1:
                p *= max(0.1, 1.0 - rho)
            if i > j:
                p1 += p
            elif i == j:
                p0 += p
            else:
                p2 += p
    tot = max(1e-6, p1 + p0 + p2)
    r1 = round((p1 / tot) * 100, 1)
    r2 = round((p2 / tot) * 100, 1)
    r0 = round(max(5.0, 100.0 - r1 - r2), 1)
    return [r1, r0, r2]


def build_round_predictions(official_games, stats, home_adv, round_num_str, deadline_str, market_votes, actual_results, jleague_info, now_jst, goal3_frames=None, recent_dates=None):
    if not official_games:
        return None
    wds = ["月", "火", "水", "木", "金", "土", "日"]
    sorted_by_date = sorted(official_games, key=lambda x: x[1])
    udates = []
    for g in sorted_by_date:
        day_only = g[3].split(" ")[0]
        if day_only not in udates:
            udates.append(day_only)
    d_label = "・".join(udates[:2])

    # home_adv + away_adv = 2.00 に厳密正規化（総得点の系統インフレを防止）
    eff_home_adv = max(1.04, min(1.14, float(home_adv)))
    away_adv = round(2.00 - eff_home_adv, 3)

    matches = []
    for g in official_games:
        f_idx, m_date, iso_d, ds, hn, an = g[0], g[1], g[2], g[3], g[4], g[5]
        jl = (jleague_info or {}).get((hn, an), {})
        ko_str = jl.get("ko") or (g[6] if len(g) > 6 and g[6] else "14:00")
        live_confirmed = bool(jl.get("announced", False))
        ds_fixed = "{}月{}日({}) {}".format(m_date.month, m_date.day, wds[m_date.weekday()], ko_str)

        default_st = {"div": "J1", "l_avg": 1.30, "pl": 20, "atk": 1.30, "def_v": 1.30, "form_mult": 1.0, "draw_rate": 0.25, "rk": 10, "trend": ""}
        hs = stats.get(hn, default_st)
        as_ = stats.get(an, default_st)
        l_avg_h = hs.get("l_avg", 1.30)
        l_avg_a = as_.get("l_avg", 1.30)
        l_avg = (l_avg_h + l_avg_a) / 2.0

        # 1) 異リーグ対戦のカテゴリ格差補正（J1 > J2 > J3）
        tier_val = {"J1": 1.00, "J2": 0.88, "J3": 0.78}
        h_tier = tier_val.get(hs.get("div", "J1"), 1.00)
        a_tier = tier_val.get(as_.get("div", "J1"), 1.00)
        tier_ratio = h_tier / max(0.5, a_tier)

        w_mult, w_label = check_weather(hn, iso_d)
        travel_mult, travel_tag = calc_travel_penalty(hn, an)
        is_announced, lu_tag = evaluate_lineup_status(m_date, ko_str, now_jst, live_confirmed)

        h_rel = hs["atk"] * (as_["def_v"] / l_avg) * eff_home_adv * w_mult * math.sqrt(tier_ratio)
        a_rel = as_["atk"] * (hs["def_v"] / l_avg) * away_adv * w_mult * travel_mult / math.sqrt(tier_ratio)

        risk_tags = []

        # 2) 終盤モチベーション補正（30試合以降の残留争い下位 vs 中位消化試合の波乱リスク）
        h_pl, a_pl = hs.get("pl", 20), as_.get("pl", 20)
        h_rk, a_rk = hs.get("rk", 10), as_.get("rk", 10)
        if hs.get("div") == as_.get("div") and min(h_pl, a_pl) >= 30:
            if h_rk >= 16 and 7 <= a_rk <= 13:
                h_rel *= 1.04
                a_rel *= 0.97
                risk_tags.append("残留必死(H)")
            elif a_rk >= 16 and 7 <= h_rk <= 13:
                a_rel *= 1.04
                h_rel *= 0.97
                risk_tags.append("残留必死(A)")

        # 3) ドロー体質ペナルティ（両チームの平均引分率が28%超ならλ差を少し縮めて過信を防止）
        h_dr = hs.get("draw_rate", 0.25)
        a_dr = as_.get("draw_rate", 0.25)
        pair_dr = round((h_dr + a_dr) / 2.0, 3)
        if pair_dr >= 0.28:
            mid = (h_rel + a_rel) / 2.0
            shrink = min(0.18, (pair_dr - 0.26) * 1.5)
            h_rel = h_rel * (1.0 - shrink) + mid * shrink
            a_rel = a_rel * (1.0 - shrink) + mid * shrink
            risk_tags.append("ドロー警戒({}%)".format(int(pair_dr * 100)))

        # 4) チーム別 中2〜3日過密疲労ペナルティ（土日開催でも直前試合間隔を計測）
        if recent_dates:
            for side_label, tm_name in [("H", hn), ("A", an)]:
                prev_d = recent_dates.get(tm_name)
                if prev_d and prev_d < m_date:
                    rest_days = (m_date - prev_d).days - 1
                    if rest_days <= 2:
                        if side_label == "H":
                            h_rel *= 0.88
                            a_rel *= 1.10
                        else:
                            a_rel *= 0.88
                            h_rel *= 1.10
                        risk_tags.append("過密疲労({}:中{}日)".format(side_label, max(0, rest_days)))
                    elif rest_days == 3:
                        if side_label == "H":
                            h_rel *= 0.94
                            a_rel *= 1.05
                        else:
                            a_rel *= 0.94
                            h_rel *= 1.05
                        risk_tags.append("過密疲労({}:中3日)".format(side_label))

        # 5) 冬季ロースコア補正（11月〜2月は寒さ・芝・疲労で総得点が低下しやすい）
        if m_date.month in (11, 12, 1, 2):
            h_rel *= 0.94
            a_rel *= 0.94

        # 6) 堅守ロースコア罠の検知（両チームともリーグ平均より堅守）
        if hs["def_v"] < l_avg_h * 0.88 and as_["def_v"] < l_avg_a * 0.88:
            risk_tags.append("堅守ロースコア")

        final_h_lam = round(max(0.35, min(3.10, h_rel)), 2)
        final_a_lam = round(max(0.30, min(2.90, a_rel)), 2)
        mkt_v = market_votes.get(f_idx)
        v_is_official = bool(mkt_v)
        display_v = mkt_v if v_is_official else calc_vote_league_dc(final_h_lam, final_a_lam, pair_dr)

        grp = "A" if f_idx <= 5 else ("B" if f_idx <= 10 else "C")
        tr_note = " / {}".format(travel_tag) if travel_tag else ""
        rk_note = " / " + "・".join(risk_tags) if risk_tags else ""
        matches.append({
            "f": f_idx, "grp": grp, "h": hn, "a": an,
            "v": display_v, "v_is_official": v_is_official,
            "ko": ko_str, "lineup_confirmed": is_announced,
            "pair_draw_rate": pair_dr,
            "risk_tags": risk_tags,
            "h_xg": final_h_lam, "h_xga": final_a_lam, "a_xg": final_a_lam, "a_xga": final_h_lam,
            "analysis": "[{} | 天候:{}{}{} | {}] H:{} {} / A:{} {}".format(ds_fixed, w_label, tr_note, rk_note, lu_tag, hn, hs["trend"], an, as_["trend"])
        })

    rk = "{} (開催: {} / {})".format(round_num_str, d_label, deadline_str)
    return rk, {
        "title": "{} | 開催日: {} | 締切: {} (公式指定全{}試合)".format(round_num_str, d_label, deadline_str, len(matches)),
        "goal3_frames": goal3_frames if (goal3_frames and len(goal3_frames) == 3) else [1, 2, 3],
        "matches": matches,
        "actual_results": actual_results or {}
    }


def embed_data_into_html(out_data):
    if not os.path.exists(HTML_FILE):
        return
    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()

    pin = os.environ.get("APP_PIN", "").strip()
    if pin and "__INJECTED_PIN_HASH__" in html:
        h = hashlib.sha256(pin.encode("utf-8")).hexdigest()
        html = html.replace("__INJECTED_PIN_HASH__", h)

    json_str = json.dumps(out_data, ensure_ascii=False)
    replacement = (
        "<!-- EMBEDDED_DATA_START -->\n"
        "  <script id=\"embedded-toto-data\">window.__EMBEDDED_TOTO_DATA__ = " + json_str + ";</script>\n"
        "  <!-- EMBEDDED_DATA_END -->"
    )
    if "<!-- EMBEDDED_DATA_START -->" in html and "<!-- EMBEDDED_DATA_END -->" in html:
        html = re.sub(
            r"<!-- EMBEDDED_DATA_START -->.*?<!-- EMBEDDED_DATA_END -->",
            lambda _: replacement,
            html,
            flags=re.DOTALL
        )
    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print("[EMBEDDED] Current round set to:", out_data.get("current_round"))


def main():
    jst = datetime.timezone(datetime.timedelta(hours=9))
    now_jst = datetime.datetime.now(jst)
    today = now_jst.date()

    existing_data = load_existing_data()
    existing_rounds = existing_data.get("rounds", {})
    # 較正済みの最新ホーム優位係数（1.11）を常に適用
    home_adv = DEFAULT_HOME_ADV
    st = get_club_stats_by_league()
    if not st and isinstance(existing_data.get("club_stats"), dict):
        st = existing_data.get("club_stats", {})

    rounds = dict(existing_rounds)
    official_rounds = get_official_toto_rounds(st, today, existing_rounds)
    most_recent_rk = ""
    fallback_rk = ""

    for (rid, r_num, deadline_str, official_games, min_d, max_d) in official_rounds:
        prev_actuals = {}
        for old_k, old_v in list(rounds.items()):
            if old_k.startswith(r_num) and isinstance(old_v, dict):
                prev_actuals.update(old_v.get("actual_results", {}))
                del rounds[old_k]

        mkt_votes = get_official_vote_rates(rid)
        g3_frames = fetch_goal3_frames_for_round(rid, official_games, st)
        jleague_info = fetch_jleague_live_schedule_and_lineups(official_games, st, now_jst)
        recent_dates = fetch_recent_match_dates(official_games, st)
        actual_results = fetch_actual_results_for_round(rid, official_games, st, now_jst, prev_actuals)

        res = build_round_predictions(
            official_games, st, home_adv, r_num, deadline_str, mkt_votes, actual_results, jleague_info, now_jst, g3_frames, recent_dates
        )
        if res:
            rk, obj = res
            rounds[rk] = obj
            if not fallback_rk:
                fallback_rk = rk
            if not most_recent_rk and max_d >= today:
                most_recent_rk = rk

    update_existing_rounds_actual_results(rounds, st, now_jst)

    sorted_keys = sorted(
        rounds.keys(),
        key=lambda k: int(re.search(r"第(\d{4})回", k).group(1)) if re.search(r"第(\d{4})回", k) else 9999
    )
    rounds = {k: rounds[k] for k in sorted_keys}

    current_rk = most_recent_rk or fallback_rk or existing_data.get("current_round", "")
    if current_rk not in rounds and sorted_keys:
        current_rk = sorted_keys[0]

    out_data = {
        "current_round": current_rk,
        "last_updated": now_jst.strftime("%Y-%m-%d %H:%M JST"),
        "model_params": {"home_adv": home_adv, "version": "v6_calibrated"},
        "club_stats": st,
        "rounds": rounds
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(out_data, f, ensure_ascii=False, indent=2)

    embed_data_into_html(out_data)


if __name__ == "__main__":
    main()
