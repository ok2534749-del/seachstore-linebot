import os
import re

from dotenv import load_dotenv
from flask import Flask, abort, request
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import ApiClient, Configuration, MessagingApi
from linebot.v3.messaging.models import ReplyMessageRequest, TextMessage
from linebot.v3.webhook import WebhookHandler
from linebot.v3.webhooks import MessageEvent, TextMessageContent

from database import get_all_tags, search_stores, supabase
from regions import match_region

load_dotenv()

app = Flask(__name__)

configuration = Configuration(access_token=os.environ["LINE_CHANNEL_ACCESS_TOKEN"])
api_client = ApiClient(configuration)
messaging_api = MessagingApi(api_client)
handler = WebhookHandler(os.environ["LINE_CHANNEL_SECRET"])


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


@handler.add(MessageEvent, message=TextMessageContent)
def handle_text_message(event):
    if event.delivery_context and event.delivery_context.is_redelivery:
        return

    user_id = event.source.user_id
    text = event.message.text
    print(f"user_id: {user_id}, message: {text}")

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
