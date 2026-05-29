from sqlalchemy.orm import Session

from dao.shop_dao import ShopDAO
from dao.item_dao import ItemDAO
from dao.snapshot_dao import SnapshotDAO
from dao.item_record_dao import ItemRecordDAO
from services.analysis_service import invalidate_cache, get_analysis


def ingest_data(session: Session, data: dict) -> dict:
    for shop_data in data.get("shops", []):
        ShopDAO.create_or_update(session, {
            "shopKey": shop_data["shopKey"],
            "shopIdentity": shop_data.get("shopIdentity"),
            "shopUrl": shop_data.get("shopUrl"),
            "shopName": shop_data.get("shopName"),
            "shopNameCustomized": shop_data.get("shopNameCustomized", False),
            "createdAt": shop_data.get("createdAt"),
            "updatedAt": shop_data.get("updatedAt"),
        })

        for snapshot_data in shop_data.get("snapshots", []):
            snapshot = SnapshotDAO.create_or_update(session, {
                "snapshotId": snapshot_data["snapshotId"],
                "shopKey": shop_data["shopKey"],
                "capturedAt": snapshot_data["capturedAt"],
                "scanStatus": snapshot_data.get("scanStatus", "completed"),
            })

            for item_data in snapshot_data.get("items", []):
                if item_data.get("detailStatus") != "success":
                    continue

                ItemDAO.create_or_update(session, {
                    "itemId": item_data["itemId"],
                    "title": item_data.get("title"),
                    "wantCount": item_data.get("wantCount", 0),
                    "viewCount": item_data.get("viewCount", 0),
                })

                ItemRecordDAO.create_or_update(session, {
                    "itemId": item_data["itemId"],
                    "snapshotId": snapshot.id,
                    "capturedAt": snapshot_data["capturedAt"],
                    "wantCount": item_data.get("wantCount", 0),
                    "viewCount": item_data.get("viewCount", 0),
                })

    invalidate_cache()
    return get_analysis(session, refresh=True)
