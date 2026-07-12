# Step 2：Supabase 建表 + database.py

## 目標

建立三張資料表，實作 Supabase 讀寫函式。

## 執行前需要的資訊

| 項目 | 必填 | 說明 |
|------|:----:|------|
| Supabase 帳號 | ✓ | https://supabase.com/ |
| Supabase 專案 | ✓ | 已建立 |
| `SUPABASE_URL` | ✓ | Project Settings → API → Project URL（格式 `https://xxxxx.supabase.co`，**不含** `/rest/v1/` 路徑） |
| `SUPABASE_SERVICE_ROLE_KEY` | ✓ | `service_role` secret（**不是** `anon` key） |
| Step 1 完成 | ✓ | 需要管理者 `user_id` |
| 管理者 LINE `user_id` | ✓ | 從 Step 1 Flask log 取得 |
| LINE 金鑰 | ✓ | Step 1 已設定，沿用 |
| GitHub / Render | ✗ | Step 6 才需要 |

## 建立檔案

- `schema.sql`
- `database.py`

## schema.sql

```sql
CREATE TABLE stores (
    store_id SERIAL PRIMARY KEY,
    store_name TEXT NOT NULL UNIQUE,
    tags TEXT[] DEFAULT '{}',
    city TEXT,
    district TEXT,
    zipcode TEXT
);

CREATE INDEX idx_stores_tags ON stores USING GIN (tags);

CREATE TABLE menu (
    id SERIAL PRIMARY KEY,
    store_id INTEGER REFERENCES stores(store_id),
    item_name TEXT NOT NULL,
    price INTEGER NOT NULL,
    UNIQUE (store_id, item_name)
);

CREATE TABLE admins (
    line_user_id TEXT PRIMARY KEY
);
```

`UNIQUE (store_id, item_name)` 供 CSV 重複上傳時 upsert。

`tags` 改用 `TEXT[]`（搭配 GIN index）而非逗號分隔字串，避免子字串誤判並支援索引查詢；`city`/`district`/`zipcode` 依 `RefData/CountyCityDistrict.txt` 比對填入，供地區查詢用。

## database.py 函式

| 函式 | 用途 |
|------|------|
| `is_admin(user_id)` | 檢查是否為管理者 |
| `upsert_store_info(name, tags, city, district, zipcode)` | 更新或新增店家資訊（標籤＋地址，見 Step 4） |
| `upsert_menu_item(store_id, item_name, price)` | 新增或更新品項 |
| `get_all_tags()` | 取得目前所有出現過的標籤（見 Step 3） |
| `search_stores(tags, price, city, district)` | 標籤 + 價格 + 地區交集查詢 |

## 手動操作

1. Supabase SQL Editor 執行 `schema.sql`
2. `.env` 填入 `SUPABASE_URL` 和 `SUPABASE_SERVICE_ROLE_KEY`
3. 加入管理者：

```sql
INSERT INTO admins (line_user_id) VALUES ('Uxxxxxxxx...');
```

## 驗證

| 動作 | 預期 |
|------|------|
| Supabase Table Editor | 看到 `stores` / `menu` / `admins` 三張表 |
| `admins` 表 | 有管理者 `user_id` |
| Python 呼叫 `is_admin()` | 管理者回 `True`，其他人 `False` |

## 完成標準

- [ ] 三張表建立完成
- [ ] `database.py` 5 個函式可正常呼叫
- [ ] 管理者已寫入 `admins` 表

## 下一步

→ [Step 3：自然語言查詢](step3-query.md)
