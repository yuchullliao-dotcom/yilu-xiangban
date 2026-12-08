"""讀取臺大醫院總院公開門診班表。"""
from datetime import date, datetime
import re
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import requests

BASE = "https://reg.ntuh.gov.tw/WebReg/WebReg/"
OFFICIAL_URL = BASE + "RegDeptInfo?showBlock=A&vHospCode=T0"
SCHEDULE_CODES = {
    "心臟內科": ("MED", "03"),
    "腎臟科": ("MED", "05"),
    "胸腔內科": ("MED", "06"),
    "新陳代謝科": ("MED", "09"),
    "家庭醫學科": ("FM", "02"),
    "神經科": ("NEUR", "02"),
}
DATE_LABELS = {"date", "日期", "看診日期", "門診日期", "看診時間", "門診時間", "日期時間", "看診日期時間"}
SESSIONS = {"Morning": "上午", "Afternoon": "下午", "Evening": "晚上",
            "上午": "上午", "下午": "下午", "晚上": "晚上", "夜間": "晚上", "黃昏": "晚上"}
DATE_PATTERN = re.compile(
    r"(?<!\d)(\d{4})[/-](\d{1,2})[/-](\d{1,2})(?!\d)|"
    r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)"
)
SESSION_PATTERN = re.compile("|".join(SESSIONS), re.IGNORECASE)


class ScraperError(Exception):
    """介面可以直接顯示的查詢錯誤。"""


def schedule_url(department):
    group, code = SCHEDULE_CODES[department]
    query = urlencode(dict(realSubDeptCode=code, showBlock="A",
                           vDeptCode=group, vhospCode="T0"))
    return BASE + "RegDeptSchedule?" + query


def _name_key(name):
    return "".join(name.casefold().split())


def _parse_date_and_session(value):
    match = DATE_PATTERN.search(value)
    session = SESSION_PATTERN.search(value)
    if not match or not session:
        return None
    y, m, d, m2, d2, y2 = match.groups()
    try:
        day = date(int(y or y2), int(m or m2), int(d or d2))
    except ValueError:
        return None
    session_name = session.group()
    return day, SESSIONS.get(session_name, SESSIONS.get(session_name.title()))


def parse_clinics(html, doctor="", today=None):
    """以醫師詳情標題及其後的日期欄配對，避免把不同醫師的時段混在一起。"""
    if today is None:
        today = datetime.now(ZoneInfo("Asia/Taipei")).date()
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    seen = set()
    valid_records = 0
    results = []
    keyword = _name_key(doctor)
    for heading in headings:
        title = heading.get_text(" ", strip=True)
        parts = re.split(r"[|｜]", title, maxsplit=1)
        if len(parts) < 2 or not parts[0].strip():
            continue
        name = parts[0].strip()
        tokens = []
        for node in heading.next_elements:
            if getattr(node, "name", None) in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                break
            if isinstance(node, str) and node.strip():
                tokens.append(node.strip())
                if len(tokens) >= 30:
                    break
        for i, token in enumerate(tokens):
            if token.casefold().rstrip(" :：") in DATE_LABELS:
                parsed = _parse_date_and_session(" ".join(tokens[i + 1:i + 8]))
                if parsed:
                    break
        else:
            continue
        day, session = parsed
        valid_records += 1
        key = (name, day, session)
        if day >= today and keyword in _name_key(name) and key not in seen:
            seen.add(key)
            results.append(dict(doctor=name, visit_date=day.isoformat(), session=session))
    if not valid_records:
        raise ScraperError("無法辨識官網班表格式。請開啟官方班表，確認後手動輸入。")
    return sorted(results, key=lambda row: (row["visit_date"], list(SESSIONS.values()).index(row["session"]), row["doctor"]))


def search_clinics(department, doctor=""):
    url = schedule_url(department)
    try:
        response = requests.get(url, timeout=(5, 12),
                                headers={"Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"})
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ScraperError("目前無法連線到臺大醫院班表。請稍後再試，或手動輸入。") from exc
    return parse_clinics(response.content, doctor)
