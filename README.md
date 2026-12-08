# 醫路相伴：醫院掛號與取藥時間提醒系統

第 I 組期末專題。幫助需要跨科就醫、長期服藥的患者與家屬，集中管理掛號、回診與領藥時程，並自動寫入 Google 日曆提醒。

> 結果僅供參考，請以醫院公告與醫囑為準。門診資料來自醫院公開班表，掛號由使用者至官網完成。

## 功能

- **回診管理**：可查詢公開門診班表並帶入回診表單。確認科別、醫師、看診日與掛號規則（看診前 N 天幾點開放），自動算出掛號提醒時間，建立掛號與回診日曆事件；可改期、刪除
- **藥物管理**：輸入領藥日、數量、每日服用量，算出用完日與領藥提醒日（預設提前 7 天）；領藥後可更新
- **總覽**：集中顯示近期掛號、回診與藥物剩餘天數，7 天內用完的藥物會顯示警示
- **設定與授權**：Google 日曆授權、提前天數設定、匯出 .ics 備援

## 檔案結構

| 檔案 | 說明 |
| --- | --- |
| `app.py` | 介面層（Gradio 4 個分頁） |
| `services.py` | 功能流程：驗證 → 計算 → 存檔 → 同步日曆 |
| `scraper.py` | 臺大醫院公開門診班表查詢 |
| `validators.py` | 輸入驗證 |
| `date_calc.py` | 日期計算 |
| `db.py` | SQLite 資料存取 |
| `calendar_sync.py` | Google Calendar OAuth 與事件同步 |
| `export_ics.py` | 匯出 .ics |
| `tests/test_scraper.py` | 爬蟲與介面測試 |
| `yilu_colab.ipynb` | 在 Google Colab 執行的筆記本 |

## 在 Google Colab 執行

1. 把所有 `.py`、`requirements.txt`、`tests/` 上傳到 Google Drive 的 `MyDrive/yilu`
2. 用 Colab 打開 `yilu_colab.ipynb`，依序執行
3. 最後一格會產生 `https://xxxx.gradio.live` 網址，打開即可使用

## 設定 Google 日曆（選用）

1. 到 [Google Cloud Console](https://console.cloud.google.com/) 建立專案，啟用 **Google Calendar API**
2. 設定 OAuth 同意畫面（測試模式），把組員的 Gmail 加入「測試使用者」
3. 建立 OAuth 用戶端 ID，類型選 **電腦版應用程式**，下載 JSON 並改名為 `credentials.json`，放到 `MyDrive/yilu`
4. 在網頁的「設定與授權」分頁按「產生 Google 授權網址」→ 按允許 → 把跳轉後的 localhost 網址貼回來

`credentials.json`、`token.json`、`yilu.db` 含個人資料與憑證，**不要上傳到 GitHub**（已列在 `.gitignore`）。

## 執行測試

```
python -m unittest discover -s tests -v
```

## 使用套件

Python、Gradio、sqlite3、datetime、google-api-python-client、google-auth-oauthlib、pandas、requests、beautifulsoup4

## 臺大醫院總院門診爬蟲

1. Colab：解壓後把專案內容上傳至 Google Drive 的 `MyDrive/yilu`，開啟隨附筆記本並依序執行。
2. 本機：執行 `python -m pip install -r requirements.txt`，再執行 `python app.py`。
3. 開啟「回診管理」，選擇科別，輸入醫師姓名或留空，按「查詢門診」。
4. 選擇結果並按「帶入看診表單」。依官網確認掛號規則，再預覽或建立提醒。

目前涵蓋心臟內科、腎臟科、胸腔內科、新陳代謝科、家庭醫學科，以及神經科的一般神經門診。
其餘科別與無法讀取班表時可手動填寫。查詢結果是公開班表，名額、停診及初複診條件以當下官網為準。
