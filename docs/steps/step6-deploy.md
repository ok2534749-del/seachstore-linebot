# Step 6：Render 部署

## 目標

部署到 Render Starter，正式環境上線。

## 執行前需要

| 項目 | 必填 |
|------|:----:|
| Step 1～5 完成 | ✓ |
| GitHub repo（程式碼已 push） | ✓ |
| Render 帳號 | ✓ |
| 4 個環境變數 | ✓ |

詳細金鑰與帳號說明見 [ENVIRONMENT.md](../ENVIRONMENT.md)。

## Render 設定

| 項目 | 值 |
|------|-----|
| Service type | Web Service |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app` |
| Plan | Starter（$7/月，避免免費方案休眠） |

## Environment Variables

```
LINE_CHANNEL_SECRET=...
LINE_CHANNEL_ACCESS_TOKEN=...
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_SERVICE_ROLE_KEY=...
```

## 部署步驟

1. Push 程式碼到 GitHub
2. Render Dashboard → New Web Service → 連接 repo
3. 填入 Build / Start Command 與環境變數
4. Deploy → 取得公開 URL（例如 `https://searchstore-linebot.onrender.com`）
5. LINE Console → Webhook URL 改為 `https://<service>.onrender.com/callback`
6. 點 Verify → 確認 Success

## 部署後驗證

| # | 動作 | 預期 |
|---|------|------|
| 1 | `curl https://<service>.onrender.com/` | 200 OK |
| 2 | LINE 傳「測試」 | Bot 有回覆 |
| 3 | `便宜的飲料店 價位在50元` | 回正確店家 |

## 完成標準

- [ ] Render 服務運行中
- [ ] LINE Webhook Verify 成功
- [ ] 正式環境端到端測試通過

## 可選

- [cron-job.org](https://cron-job.org/) 每 5 天 ping `GET /`，避免 Supabase 7 天無流量被暫停
