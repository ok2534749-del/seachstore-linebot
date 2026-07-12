# 環境資訊與部署準備

## 帳號清單


| 服務                                              | 用途                | 費用           | 何時需要      |
| ----------------------------------------------- | ----------------- | ------------ | --------- |
| [LINE Developers](https://developers.line.biz/) | Messaging API Bot | 免費           | Step 1    |
| [Supabase](https://supabase.com/)               | PostgreSQL        | 免費           | Step 2    |
| [ngrok](https://ngrok.com/)                     | 本機暴露給 LINE        | 免費           | Step 1 測試 |
| [GitHub](https://github.com/)                   | 程式碼 repo          | 免費           | Step 6    |
| [Render](https://render.com/)                   | 雲端主機              | $7/月 Starter | Step 6    |


---

## 環境變數（.env）


| 變數                          | 來源                                | Step 需要 |
| --------------------------- | --------------------------------- | ------- |
| `LINE_CHANNEL_SECRET`       | LINE Console → Basic settings     | Step 1  |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE Console → Messaging API      | Step 1  |
| `SUPABASE_URL`              | Supabase → Project Settings → API | Step 2  |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase → `service_role` key     | Step 2  |
| `PORT`                      | 本機設定，預設 5000                      | Step 1  |


`.env.example` 範本：

```
LINE_CHANNEL_SECRET=
LINE_CHANNEL_ACCESS_TOKEN=
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
PORT=5000
```

---

## Step 1 需要準備


| 項目                          | 必填            |
| --------------------------- | ------------- |
| LINE Developers 帳號          | ✓             |
| Messaging API Channel（已建立）  | ✓             |
| `LINE_CHANNEL_SECRET`       | ✓             |
| `LINE_CHANNEL_ACCESS_TOKEN` | ✓             |
| ngrok                       | ✓             |
| Python 3.10+                | ✓             |
| Supabase 金鑰                 | ✗（Step 2 才需要） |


---

## 本機 Webhook 設定（ngrok）

LINE Webhook 需要**公開的 HTTPS URL**，本機 `localhost` 無法直接被 LINE 連線。
透過 ngrok 把本機 port 轉成公開網址，是本機測試的標準做法。

### 原理

```
LINE 伺服器 → https://abc123.ngrok-free.app/callback
                      ↓（ngrok 轉發）
                本機 localhost:5000/callback
```

### 前置：安裝 ngrok

1. 至 [ngrok.com](https://ngrok.com/) 註冊帳號（免費方案即可）
2. 安裝 ngrok 並設定 authtoken（官網 Installation 頁面有說明）：

```bash
# 例：Linux
curl -sSL https://ngrok-agent.s3.amazonaws.com/ngrok.asc \
  | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null \
  && echo "deb https://ngrok-agent.s3.amazonaws.com buster main" \
  | sudo tee /etc/apt/sources.list.d/ngrok.list \
  && sudo apt update && sudo apt install ngrok

ngrok config add-authtoken <你的_authtoken>
```

### 設定流程

**終端 A — 啟動 Flask**

```bash
cd /home/kino/projects/searchstore-linebot
python app.py
```

確認服務跑在 `http://localhost:5000`，Webhook 路徑為 `/callback`。

**終端 B — 啟動 ngrok**

```bash
ngrok http 5000
```

記下輸出中的 HTTPS 網址，例如：

```
Forwarding   https://abc123.ngrok-free.app -> http://localhost:5000
```

**LINE Developers Console 設定**

至 [LINE Developers Console](https://developers.line.biz/console/) → 你的 Channel → **Messaging API**：


| 設定                  | 值                                        |
| ------------------- | ---------------------------------------- |
| Webhook URL         | `https://abc123.ngrok-free.app/callback` |
| Use webhook         | **Enabled（開啟）**                          |
| Auto-reply messages | **Disabled（關閉）**                         |
| Greeting messages   | Disabled（建議關閉）                           |


1. 將 Webhook URL 貼上（結尾必須是 `/callback`）
2. 按 **Verify** → 應顯示 **Success**
3. 用手機 LINE 掃 QR Code 加 Bot 為好友
4. 傳「測試」→ Bot 應回覆；Flask 終端應有 log

### 注意事項


| 項目          | 說明                                                                 |
| ----------- | ------------------------------------------------------------------ |
| URL 會變      | 免費版每次重開 ngrok，網址不同 → 需回 LINE Console **更新 Webhook URL** 並重新 Verify |
| 電腦要開著       | 關掉 Flask 或 ngrok，Bot 就收不到訊息                                        |
| 本機跑 HTTP 即可 | HTTPS 由 ngrok 提供，Flask 不需自己申請 SSL                                  |
| 2 人試用夠用     | 免費版流量限制對開發測試足夠                                                     |


### 常見問題


| 問題              | 可能原因                     | 解法                                        |
| --------------- | ------------------------ | ----------------------------------------- |
| Verify 失敗       | Flask 沒跑、port 錯、路徑錯      | 確認 `python app.py` 在跑，URL 結尾是 `/callback` |
| Verify 成功但收不到訊息 | 沒加 Bot 好友                | 掃 QR Code 加好友                             |
| Bot 回兩次         | Auto-reply 沒關            | 關閉 Auto-reply messages                    |
| 回覆 400 簽章錯誤     | `LINE_CHANNEL_SECRET` 填錯 | 檢查 `.env` 是否與 LINE Console 一致             |


### 本機 vs 正式環境


|             | 本機測試（ngrok）                | 正式部署（Render）                             |
| ----------- | -------------------------- | ---------------------------------------- |
| Webhook URL | `https://<ngrok>/callback` | `https://<render>.onrender.com/callback` |
| 服務跑在哪       | 你的電腦                       | Render 雲端                                |
| 需要 ngrok    | 是                          | 否                                        |
| URL 固定嗎     | 否（免費版每次重開會變）               | 是                                        |


---

## Step 2 需要準備


| 項目                                             | 必填            |
| ---------------------------------------------- | ------------- |
| Supabase 帳號                                    | ✓             |
| Supabase 專案（已建立）                               | ✓             |
| `SUPABASE_URL`                                 | ✓             |
| `SUPABASE_SERVICE_ROLE_KEY`（**不是** `anon` key） | ✓             |
| Step 1 完成                                      | ✓             |
| 管理者 LINE `user_id`                             | ✓             |
| GitHub / Render                                | ✗（Step 6 才需要） |


---

## Step 6 額外需要


| 項目                         | 必填  |
| -------------------------- | --- |
| GitHub repo                | ✓   |
| Render 帳號 + Starter 方案     | ✓   |
| 4 個環境變數填入 Render Dashboard | ✓   |


---

## LINE Console 設定


| 設定                  | 本機測試                       | 正式部署                                     |
| ------------------- | -------------------------- | ---------------------------------------- |
| Webhook URL         | `https://<ngrok>/callback` | `https://<render>.onrender.com/callback` |
| Use webhook         | 開啟                         | 開啟                                       |
| Auto-reply messages | 關閉                         | 關閉                                       |
| Greeting messages   | 關閉                         | 關閉                                       |


**Bot 基本資訊（建立 Channel 時填）：**

- Channel 名稱、圖示、說明
- QR Code 給試用者加好友

---

## Supabase 手動操作

1. SQL Editor 執行 `schema.sql`
2. 加入管理者：

```sql
INSERT INTO admins (line_user_id) VALUES ('Uxxxxxxxx...');
```

---

## 管理者 user_id 取得方式

1. 本機跑 `app.py`，用 LINE 傳訊息，從 Flask 終端 log 看 `user_id`
2. LINE Developers Console → Messaging API → Webhook event 日誌

---

## Render 設定（Step 6）


| 項目            | 值                                 |
| ------------- | --------------------------------- |
| Service type  | Web Service                       |
| Runtime       | Python 3                          |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app`                |
| Plan          | Starter（$7/月）                     |


Environment Variables（4 項，與 `.env` 相同）：

```
LINE_CHANNEL_SECRET=...
LINE_CHANNEL_ACCESS_TOKEN=...
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_SERVICE_ROLE_KEY=...
```

---

## 部署前檢查清單

- LINE Channel 已建立，取得 Secret + Access Token
- Supabase 專案已建立，`schema.sql` 已執行
- 管理者 LINE `user_id` 已寫入 `admins` 表
- 程式碼已 push 到 GitHub
- Render 服務已建立，4 個環境變數已填
- LINE Webhook URL 已改為 Render URL 且 Verify 成功
- 兩位試用者已加 Bot 為好友

---

## 可選（非 MVP 必要）


| 項目                                    | 用途                                       |
| ------------------------------------- | ---------------------------------------- |
| [cron-job.org](https://cron-job.org/) | 每 5 天 ping `GET /`，避免 Supabase 7 天無流量被暫停 |
| 自訂網域                                  | Render 支援綁定自己的 domain                    |


