from sqlalchemy.orm import Session

from backend.models.shop import Shop
from backend.dao.snapshot_dao import SnapshotDAO
from backend.dao.item_record_dao import ItemRecordDAO
from backend.dao.item_dao import ItemDAO


class ShopDAO:
    @staticmethod
    def get_all(session: Session) -> list[Shop]:
        return session.query(Shop).order_by(Shop.shop_name).all()

    @staticmethod
    def get_by_key(session: Session, shop_key: str) -> Shop | None:
        return session.query(Shop).filter(Shop.shop_key == shop_key).first()

    @staticmethod
    def update_name(session: Session, shop_key: str, name: str) -> bool:
        shop = session.query(Shop).filter(Shop.shop_key == shop_key).first()
        if not shop:
            return False
        shop.shop_name = name
        shop.shop_name_customized = 1
        session.commit()
        return True

    @staticmethod
    def create_or_update(session: Session, data: dict) -> Shop:
        shop = session.query(Shop).filter(Shop.shop_key == data["shopKey"]).first()
        if shop:
            shop.shop_identity = data.get("shopIdentity")
            shop.shop_url = data.get("shopUrl")
            shop.shop_name = data.get("shopName")
            shop.shop_name_customized = int(data.get("shopNameCustomized", False))
            shop.created_at = data.get("createdAt")
            shop.updated_at = data.get("updatedAt")
            shop.last_scan_at = data.get("lastScanAt")
            shop.last_scan_status = data.get("lastScanStatus")
            shop.snapshot_count = data.get("snapshotCount", 0)
            shop.item_count = data.get("itemCount", 0)
            shop.on_sale_count = data.get("onSaleCount", 0)
        else:
            shop = Shop(
                shop_key=data["shopKey"],
                shop_identity=data.get("shopIdentity"),
                shop_url=data.get("shopUrl"),
                shop_name=data.get("shopName"),
                shop_name_customized=int(data.get("shopNameCustomized", False)),
                created_at=data.get("createdAt"),
                updated_at=data.get("updatedAt"),
                last_scan_at=data.get("lastScanAt"),
                last_scan_status=data.get("lastScanStatus"),
                snapshot_count=data.get("snapshotCount", 0),
                item_count=data.get("itemCount", 0),
                on_sale_count=data.get("onSaleCount", 0),
            )
            session.add(shop)
        session.commit()
        session.refresh(shop)
        return shop

    @staticmethod
    def delete(session: Session, shop_key: str) -> bool:
        shop = session.query(Shop).filter(Shop.shop_key == shop_key).first()
        if not shop:
            return False

        # 级联删除：快照 → 商品记录 → 商品
        snap_ids = SnapshotDAO.delete_by_shop(session, shop_key)
        if snap_ids:
            ItemRecordDAO.delete_by_snapshot_ids(session, snap_ids)
        ItemDAO.delete_by_shop(session, shop_key)

        session.delete(shop)
        session.commit()
        return True

    @staticmethod
    def batch_delete(session: Session, shop_keys: list[str]) -> int:
        """批量删除店铺，返回实际删除的行数"""
        # 级联删除：快照 → 商品记录 → 商品
        snap_ids = SnapshotDAO.delete_by_shop_keys(session, shop_keys)
        if snap_ids:
            ItemRecordDAO.delete_by_snapshot_ids(session, snap_ids)
        ItemDAO.delete_by_shop_keys(session, shop_keys)

        result = session.query(Shop).filter(Shop.shop_key.in_(shop_keys)).delete(
            synchronize_session=False
        )
        session.commit()
        return result

    @staticmethod
    def update_scan_limit(session: Session, shop_key: str, scan_limit: int | None) -> bool:
        shop = session.query(Shop).filter(Shop.shop_key == shop_key).first()
        if not shop:
            return False
        shop.scan_limit = scan_limit
        session.commit()
        return True

    @staticmethod
    def clear_all_current_batch(session: Session) -> None:
        session.query(Shop).update({Shop.is_current_batch: False})
        session.commit()

    @staticmethod
    def mark_current_batch(session: Session, shop_keys: list[str]) -> None:
        session.query(Shop).filter(Shop.shop_key.in_(shop_keys)).update(
            {Shop.is_current_batch: True},
            synchronize_session=False
        )
        session.commit()
