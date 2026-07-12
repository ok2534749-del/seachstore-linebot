# Step 4：管理者 CSV 上傳

## 目標

管理者上傳 CSV 更新售價，店名不存在則自動新增。

## 執行前需要

- Step 1～3 完成
- `admins` 表已有管理者 `user_id`

## CSV 格式

```csv
store_name,item_name,price
珍珠茶坊,珍珠奶茶,50
珍珠茶坊,紅茶,30
```

- 第一列可為標題列（自動跳過）
- 每列三欄：`店名,品項,價格`

## 處理流程

1. 收到 File 訊息
2. `is_admin` 檢查 → 非管理者回「無權限」
3. `line_bot_api.get_message_content(message_id)` 下載檔案
4. 解析 CSV，每列 `get_or_create_store` → `upsert_menu_item`
5. 回覆摘要：「成功更新 N 筆，新增 M 間店家」

## 錯誤處理

- 格式錯誤、非數字價格 → 回覆錯誤行號
- 空檔案 → 提示正確格式

## 驗證

| 動作 | 預期 |
|------|------|
| 管理者上傳 CSV | 成功訊息 |
| Supabase `menu` 表 | 資料更新；新店自動建立 |
| 非管理者上傳 CSV | 「無權限」 |

## 完成標準

- [ ] CSV 上傳成功寫入 DB
- [ ] 重複上傳同一品項會更新價格（upsert）
- [ ] 權限檢查正常

## 下一步

→ [Step 5：標籤指令](step5-tags.md)
