"""
清空数据库所有数据，然后将 old-data/goofish_data.json 导入数据库。
用法: python import_json.py
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shared.database import DATABASE_PATH, init_db, get_db
from goofish_collector.storage.db_storage import DbStorage

JSON_PATH = Path(__file__).parent / "old-data" / "goofish_data.json"

def clear_all(conn: sqlite3.Connection):
    tables = ["item_records", "snapshots", "items", "shop_group_assign", "shops", "shop_groups"]
    for t in tables:
        conn.execute(f"DELETE FROM {t}")
    conn.commit()
    print("OK: 数据库已清空")

def main():
    init_db()
    conn = get_db()
    clear_all(conn)
    conn.close()

    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    shops = data.get("shops", [])
    storage = DbStorage()

    for i, shop in enumerate(shops, 1):
        storage.save_shop_data(shop)
        name = shop.get('shopName', shop['shopKey'])
        print(f"  [{i}/{len(shops)}] {name}")

    print(f"\nDone: {len(shops)} shops imported")

if __name__ == "__main__":
    main()
