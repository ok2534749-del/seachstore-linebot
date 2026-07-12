import os

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

supabase: Client = create_client(
    os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"]
)


def is_admin(user_id: str) -> bool:
    result = supabase.table("admins").select("line_user_id").eq("line_user_id", user_id).execute()
    return len(result.data) > 0


def get_or_create_store(name: str) -> dict:
    result = supabase.table("stores").select("*").eq("store_name", name).execute()
    if result.data:
        return result.data[0]
    result = supabase.table("stores").insert({"store_name": name}).execute()
    return result.data[0]


def upsert_menu_item(store_id: int, item_name: str, price: int) -> dict:
    result = (
        supabase.table("menu")
        .upsert(
            {"store_id": store_id, "item_name": item_name, "price": price},
            on_conflict="store_id,item_name",
        )
        .execute()
    )
    return result.data[0]


def update_store_tags(store_name: str, tags: str) -> dict:
    result = (
        supabase.table("stores").update({"tags": tags}).eq("store_name", store_name).execute()
    )
    return result.data[0]


def search_stores(tags: list[str] | None = None, price: int | None = None) -> list[dict]:
    query = supabase.table("stores").select("*")
    for tag in tags or []:
        query = query.ilike("tags", f"%{tag}%")

    if price is not None:
        menu_result = supabase.table("menu").select("store_id").lte("price", price).execute()
        store_ids = {row["store_id"] for row in menu_result.data}
        if not store_ids:
            return []
        query = query.in_("store_id", list(store_ids))

    return query.execute().data
