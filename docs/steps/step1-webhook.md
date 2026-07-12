# Step 1：Webhook 收發

## 目標

建立 Flask 服務，接收 LINE webhook，驗證簽章，回覆固定訊息。

## 執行前需要的資訊

| 項目 | 必填 | 說明 |
|------|:----:|------|
| LINE Developers 帳號 | ✓ | https://developers.line.biz/ |
| Messaging API Channel | ✓ | 已建立並取得金鑰 |
| `LINE_CHANNEL_SECRET` | ✓ | Basic settings → Channel secret |
| `LINE_CHANNEL_ACCESS_TOKEN` | ✓ | Messaging API → Issue channel access token |
| ngrok | ✓ | 本機測試用 |
| Python 3.10+ | ✓ | |
| Supabase 金鑰 | ✗ | Step 2 才需要，可先留空 |

## 建立檔案

- `requirements.txt`
- `.env.example` / `.env`
- `.gitignore`
- `app.py`

## requirements.txt

```
flask
line-bot-sdk
supabase
python-dotenv
gunicorn
```

## app.py 功能

- `GET /` → 回傳 `ok`（健康檢查）
- `POST /callback` → LINE 簽章驗證（`X-Line-Signature`）
- 收到文字訊息 → 回覆「收到」
- log 印出 `user_id`（供 Step 2 設定 admin 用）
- 略過 `deliveryContext.isRedelivery` 事件

## 本機執行

```bash
# 終端 A
python app.py

# 終端 B
ngrok http 5000
```

**LINE Console 設定：**

| 設定 | 值 |
|------|-----|
| Webhook URL | `https://<ngrok網址>/callback` |
| Use webhook | 開啟 |
| Auto-reply messages | 關閉 |
| Greeting messages | 關閉（建議） |

## 驗證

| 動作 | 預期 |
|------|------|
| LINE 傳「測試」 | Bot 回「收到」 |
| Flask log | 顯示 `user_id` |
| LINE Webhook Verify | Success |

## 完成標準

- [ ] Bot 能收發訊息
- [ ] 已取得至少一位管理者的 LINE `user_id`

## 下一步

→ [Step 2：Supabase](step2-supabase.md)
