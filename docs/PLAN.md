# LINE Bot 店家查詢系統 — 開發計畫

## 專案目標

開發 LINE Bot，讓消費者用自然語言查詢店家（例如「便宜的飲料店 價位在50元」），管理者透過 CSV 上傳售價、指令標記店家標籤。

## 原則（KISS）

- **最少檔案**：`app.py`（業務邏輯）+ `database.py`（Supabase）
- **不做**：pytest、seed 腳本、handlers 子目錄、render.yaml
- **驗證**：本機 ngrok + LINE 手動測 5 項；部署後再測一次

## 架構

```
LINE → POST /callback → app.py → database.py → Supabase
```

## 程式檔案

| 檔案 | 用途 |
|------|------|
| `app.py` | Webhook、訊息路由、解析、回覆 |
| `database.py` | Supabase CRUD 與查詢 |
| `schema.sql` | 建表 SQL |
| `requirements.txt` | Python 套件 |
| `.env.example` | 環境變數範本 |

## 開發順序

| Step | 內容 | 文件 |
|------|------|------|
| 1 | Webhook 收發 | [step1-webhook.md](steps/step1-webhook.md) |
| 2 | Supabase 建表 + database.py | [step2-supabase.md](steps/step2-supabase.md) |
| 3 | 自然語言查詢 | [step3-query.md](steps/step3-query.md) |
| 4 | 更新店家資訊（標籤＋地址） | [step4-update-store-info.md](steps/step4-update-store-info.md) |
| 5 | 更新菜單 | [step5-update-menu.md](steps/step5-update-menu.md) |
| 6 | Render 部署 | [step6-deploy.md](steps/step6-deploy.md) |

環境與金鑰設定見 [ENVIRONMENT.md](ENVIRONMENT.md)。

## 驗證清單（5 項）

| # | 動作 | 預期 |
|---|------|------|
| 1 | 傳「測試」 | Bot 有回覆 |
| 2 | `便宜的飲料店 價位在50元` | 回正確店家 + 品項 |
| 3 | 管理者上傳 CSV | 成功訊息 |
| 4 | `標籤 珍珠茶坊 便宜,飲料` | 成功 |
| 5 | 非管理者上傳 CSV | 無權限 |

部署後：Webhook 改 Render URL，再跑 #1、#2。

## 風險（接受即可）

- Supabase 免費方案 7 天無流量會暫停
- 價格只精準符合，不做模糊搜尋
- Service Role Key 只放 `.env`，不進 git
