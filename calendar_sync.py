"""日曆同步模組：Google Calendar OAuth 授權與事件的建立／更新／刪除。

Colab 沒辦法自動跳出授權視窗，所以分兩步：
1. get_auth_url()：產生授權網址，使用者打開、按「允許」
2. finish_auth(貼回來的網址或授權碼)：換到 token，存成 token.json

授權後瀏覽器會跳到一個打不開的 http://localhost/... 頁面，這是正常的，
把整個網址複製回來貼上即可。
"""
import os
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
TIMEZONE = "Asia/Taipei"

CREDENTIALS_PATH = "credentials.json"  # Google Cloud 下載的 OAuth 用戶端檔（桌面應用程式）
TOKEN_PATH = "token.json"              # 授權後自動產生

_flow = None


def set_paths(credentials_path, token_path):
    """把憑證檔放在 Google Drive 時，用這個指定路徑。"""
    global CREDENTIALS_PATH, TOKEN_PATH
    CREDENTIALS_PATH, TOKEN_PATH = credentials_path, token_path


def get_auth_url():
    from google_auth_oauthlib.flow import Flow

    global _flow
    if not os.path.exists(CREDENTIALS_PATH):
        raise FileNotFoundError(f"找不到 {CREDENTIALS_PATH}，請先放好 Google OAuth 用戶端檔")
    _flow = Flow.from_client_secrets_file(CREDENTIALS_PATH, scopes=SCOPES, redirect_uri="http://localhost")
    url, _ = _flow.authorization_url(access_type="offline", prompt="consent")
    return url


def finish_auth(code_or_url):
    """接受整段 localhost 網址，或只有 code 的部分。"""
    if _flow is None:
        raise RuntimeError("請先產生授權網址")
    text = code_or_url.strip()
    code = parse_qs(urlparse(text).query).get("code", [text])[0]
    _flow.fetch_token(code=code)
    with open(TOKEN_PATH, "w") as f:
        f.write(_flow.credentials.to_json())
    return True


def _load_credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not os.path.exists(TOKEN_PATH):
        return None
    creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if creds.valid:
        return creds
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            with open(TOKEN_PATH, "w") as f:
                f.write(creds.to_json())
            return creds
        except Exception:
            return None  # refresh token 過期（測試模式約 7 天），需要重新授權
    return None


def is_authorized():
    try:
        return _load_credentials() is not None
    except Exception:
        return False


def get_service():
    from googleapiclient.discovery import build

    creds = _load_credentials()
    if creds is None:
        raise PermissionError("尚未授權或授權已過期，請到「設定與授權」重新授權")
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def _event_body(title, start, all_day, remind_minutes, description):
    if all_day:
        day = start.date() if isinstance(start, datetime) else start
        times = {"start": {"date": day.isoformat()},
                 "end": {"date": (day + timedelta(days=1)).isoformat()}}
    else:
        times = {"start": {"dateTime": start.isoformat(), "timeZone": TIMEZONE},
                 "end": {"dateTime": (start + timedelta(minutes=30)).isoformat(), "timeZone": TIMEZONE}}
    return {
        "summary": title,
        "description": description or "由「醫路相伴」建立，結果僅供參考，請以醫院公告與醫囑為準",
        **times,
        "reminders": {"useDefault": False,
                      "overrides": [{"method": "popup", "minutes": int(remind_minutes)}]},
    }


def create_event(title, start, all_day=False, remind_minutes=60, description=None):
    """建立事件，回傳 event_id（要存回資料庫，之後改期才找得到）。"""
    body = _event_body(title, start, all_day, remind_minutes, description)
    event = get_service().events().insert(calendarId="primary", body=body).execute()
    return event["id"]


def update_event(event_id, title, start, all_day=False, remind_minutes=60, description=None):
    body = _event_body(title, start, all_day, remind_minutes, description)
    get_service().events().update(calendarId="primary", eventId=event_id, body=body).execute()


def delete_event(event_id):
    get_service().events().delete(calendarId="primary", eventId=event_id).execute()
