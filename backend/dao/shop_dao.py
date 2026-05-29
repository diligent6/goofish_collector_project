from sqlalchemy.orm import Session

from models.shop import Shop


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
            )
            session.add(shop)
        session.commit()
        session.refresh(shop)
        return shop
