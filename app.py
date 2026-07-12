import csv
import io
import os
import re

from dotenv import load_dotenv
from flask import Flask, abort, request
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import ApiClient, Configuration, MessagingApi, MessagingApiBlob
from linebot.v3.messaging.models import ReplyMessageRequest, TextMessage
from linebot.v3.webhook import WebhookHandler
from linebot.v3.webhooks import FileMessageContent, MessageEvent, TextMessageContent

from database import get_all_tags, is_admin, search_stores, supabase, upsert_menu_item, upsert_store_info
from regions import match_region

load_dotenv()

app = Flask(__name__)

configuration = Configuration(access_token=os.environ["LINE_CHANNEL_ACCESS_TOKEN"])
api_client = ApiClient(configuration)
messaging_api = MessagingApi(api_client)
blob_api = MessagingApiBlob(api_client)
handler = WebhookHandler(os.environ["LINE_CHANNEL_SECRET"])

MAX_CSV_SIZE = 1 * 1024 * 1024  # 1MB


@app.route("/", methods=["GET"])
def health():
    return "ok"


@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return "OK"


def parse_query(text):
    tags = [t for t in get_all_tags() if t in text]
    price = int(m.group(1)) if (m := re.search(r"(\d+)\s*元?", text)) else None
    city, district, _ = match_region(text)
    return tags, price, city, district


def format_reply(stores):
    lines = [f"找到 {len(stores)} 間符合的店家：", ""]
    for store in stores:
        items = supabase.table("menu").select("item_name, price").eq("store_id", store["store_id"]).execute().data

        header = f"【{store['store_name']}】標籤：{','.join(store['tags'])}"
        if store.get("city"):
            header += f"｜{store['city']}{store['district']}"
        lines.append(header)
        for item in items:
            lines.append(f"  · {item['item_name']} {item['price']}元")
    return "\n".join(lines)


UPDATE_MENU_PREFIX = "更新菜單-"
QUERY_PREFIX = "查詢店家"
CSV_HEADER = ["store_name", "item_name", "price"]
MENU_ROW_HEADER = ["item_name", "price"]
STORE_INFO_PATTERN = re.compile(r"^更新店家\s+(\S+)\s+(\S+)(?:\s+(.+))?\s*$")
USAGE_HINT = (
    "請使用以下指令：\n"
    "查詢店家 <標籤/價格/地區關鍵字>\n"
    "更新店家 <店名> <標籤1>,<標籤2> <地址文字>\n"
    "更新菜單-<店名>（換行接品項,價格）"
)


def find_store(store_name: str) -> dict | None:
    result = supabase.table("stores").select("store_id").eq("store_name", store_name).execute()
    return result.data[0] if result.data else None


def process_store_info(store_name: str, tags_text: str, address_text: str | None) -> str:
    tags = [t.strip() for t in tags_text.split(",") if t.strip()]
    address_text = (address_text or "").strip()

    if not address_text:
        upsert_store_info(store_name, tags, None, None, None)
        return f"已更新「{store_name}」：標籤 {','.join(tags)}"

    city, district, zipcode = match_region(address_text)
    if not city:
        return f"地址「{address_text}」無法辨識縣市/行政區，未更新"

    upsert_store_info(store_name, tags, city, district, zipcode)
    return f"已更新「{store_name}」：標籤 {','.join(tags)}｜{city}{district}"


def process_menu_csv(text: str) -> str:
    """多店家：store_name,item_name,price（File 上傳用）"""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return "空檔案，請確認格式：店名,品項,價格"

    if [c.strip() for c in rows[0]] == CSV_HEADER:
        rows = rows[1:]

    updated = 0
    errors = []

    for i, row in enumerate(rows, start=1):
        if len(row) != 3:
            errors.append(f"第{i}行：欄位數錯誤（需 3 欄）")
            continue

        store_name, item_name, price_text = (c.strip() for c in row)
        if not price_text.isdigit():
            errors.append(f"第{i}行：價格「{price_text}」非數字")
            continue

        store = find_store(store_name)
        if not store:
            errors.append(f"第{i}行：店家「{store_name}」不存在")
            continue

        upsert_menu_item(store["store_id"], item_name, int(price_text))
        updated += 1

    reply = f"成功更新 {updated} 筆"
    if errors:
        reply += "\n" + "\n".join(errors)
    return reply


def process_menu_update(store_name: str, text: str) -> str:
    """單店家：item_name,price（純文字指令用，店名來自指令前綴）"""
    store = find_store(store_name)
    if not store:
        return f"店家「{store_name}」不存在"

    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return "沒有品項資料，請確認格式：品項,價格"

    if [c.strip() for c in rows[0]] == MENU_ROW_HEADER:
        rows = rows[1:]

    updated = 0
    errors = []

    for i, row in enumerate(rows, start=1):
        if len(row) != 2:
            errors.append(f"第{i}行：欄位數錯誤（需 2 欄）")
            continue

        item_name, price_text = (c.strip() for c in row)
        if not price_text.isdigit():
            errors.append(f"第{i}行：價格「{price_text}」非數字")
            continue

        upsert_menu_item(store["store_id"], item_name, int(price_text))
        updated += 1

    reply = f"成功更新 {updated} 筆"
    if errors:
        reply += "\n" + "\n".join(errors)
    return reply


@handler.add(MessageEvent, message=FileMessageContent)
def handle_file_message(event):
    if event.delivery_context and event.delivery_context.is_redelivery:
        return

    user_id = event.source.user_id
    if not is_admin(user_id):
        reply = "無權限"
    elif not event.message.file_name.lower().endswith(".csv"):
        reply = "請上傳 CSV 檔案（副檔名須為 .csv）"
    elif event.message.file_size > MAX_CSV_SIZE:
        reply = f"檔案過大，請控制在 {MAX_CSV_SIZE // 1024 // 1024}MB 以內"
    else:
        content = blob_api.get_message_content(event.message.id)
        reply = process_menu_csv(content.decode("utf-8-sig"))

    messaging_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[TextMessage(text=reply)],
        )
    )


@handler.add(MessageEvent, message=TextMessageContent)
def handle_text_message(event):
    if event.delivery_context and event.delivery_context.is_redelivery:
        return

    user_id = event.source.user_id
    text = event.message.text
    print(f"user_id: {user_id}, message: {text}")

    if m := STORE_INFO_PATTERN.match(text):
        if not is_admin(user_id):
            reply = "無權限"
        else:
            reply = process_store_info(*m.groups())
    elif text.startswith(UPDATE_MENU_PREFIX):
        if not is_admin(user_id):
            reply = "無權限"
        else:
            first_line, _, rest = text[len(UPDATE_MENU_PREFIX):].partition("\n")
            reply = process_menu_update(first_line.strip(), rest)
    elif text.startswith(QUERY_PREFIX):
        query_text = text[len(QUERY_PREFIX):].strip()
        tags, price, city, district = parse_query(query_text)
        if not tags and price is None and not city:
            reply = "請輸入想找的標籤、價格或地區，例如：「查詢店家 便宜的飲料店 台北市大安區 價位在50元」"
        else:
            stores = search_stores(tags=tags, price=price, city=city, district=district)
            reply = format_reply(stores) if stores else "查無符合的店家"
    else:
        reply = USAGE_HINT

    messaging_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[TextMessage(text=reply)],
        )
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
