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

from database import get_all_tags, get_or_create_store, is_admin, search_stores, supabase, upsert_menu_item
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


def format_reply(stores, price):
    lines = [f"找到 {len(stores)} 間符合的店家：", ""]
    for store in stores:
        query = supabase.table("menu").select("item_name, price").eq("store_id", store["store_id"])
        if price is not None:
            query = query.eq("price", price)
        items = query.execute().data

        header = f"【{store['store_name']}】標籤：{','.join(store['tags'])}"
        if store.get("city"):
            header += f"｜{store['city']}{store['district']}"
        lines.append(header)
        for item in items:
            lines.append(f"  · {item['item_name']} {item['price']}元")
    return "\n".join(lines)


UPDATE_PREFIX = "更新店家"
CSV_HEADER = ["store_name", "item_name", "price", "city", "district", "zipcode"]


def process_csv_text(text: str) -> str:
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return "空檔案，請確認格式：店名,品項,價格,縣市,行政區,郵遞區號"

    if [c.strip() for c in rows[0]] == CSV_HEADER:
        rows = rows[1:]

    existing_names = {s["store_name"] for s in supabase.table("stores").select("store_name").execute().data}
    updated = 0
    new_stores = set()
    errors = []

    for i, row in enumerate(rows, start=1):
        if len(row) != 6:
            errors.append(f"第{i}行：欄位數錯誤（需 6 欄）")
            continue

        store_name, item_name, price_text, city, district, zipcode = (c.strip() for c in row)
        if not price_text.isdigit():
            errors.append(f"第{i}行：價格「{price_text}」非數字")
            continue

        store = get_or_create_store(store_name, city=city, district=district, zipcode=zipcode)
        if store_name not in existing_names:
            new_stores.add(store_name)
        upsert_menu_item(store["store_id"], item_name, int(price_text))
        updated += 1

    reply = f"成功更新 {updated} 筆，新增 {len(new_stores)} 間店家"
    if errors:
        reply += "\n" + "\n".join(errors)
    return reply


def process_csv(content: bytes) -> str:
    return process_csv_text(content.decode("utf-8-sig"))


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
        reply = process_csv(content)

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

    if text.startswith(UPDATE_PREFIX):
        if not is_admin(user_id):
            reply = "無權限"
        else:
            csv_text = text[len(UPDATE_PREFIX):].lstrip("\n").lstrip()
            reply = process_csv_text(csv_text)
    else:
        tags, price, city, district = parse_query(text)
        if not tags and price is None and not city:
            reply = "請輸入想找的標籤、價格或地區，例如：「便宜的飲料店 台北市大安區 價位在50元」"
        else:
            stores = search_stores(tags=tags, price=price, city=city, district=district)
            reply = format_reply(stores, price) if stores else "查無符合的店家"

    messaging_api.reply_message(
        ReplyMessageRequest(
            reply_token=event.reply_token,
            messages=[TextMessage(text=reply)],
        )
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
