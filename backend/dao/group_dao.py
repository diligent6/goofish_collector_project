from sqlalchemy.orm import Session

from backend.models.shop_group import ShopGroup


class ShopGroupDAO:
    @staticmethod
    def get_all(session: Session) -> list[ShopGroup]:
        return session.query(ShopGroup).order_by(ShopGroup.name).all()

    @staticmethod
    def get_by_id(session: Session, group_id: int) -> ShopGroup | None:
        return session.query(ShopGroup).filter(ShopGroup.id == group_id).first()

    @staticmethod
    def get_by_name(session: Session, name: str) -> ShopGroup | None:
        return session.query(ShopGroup).filter(ShopGroup.name == name).first()

    @staticmethod
    def create(session: Session, name: str) -> ShopGroup:
        group = ShopGroup(name=name)
        session.add(group)
        session.commit()
        session.refresh(group)
        return group

    @staticmethod
    def update(session: Session, group_id: int, name: str) -> None:
        group = session.query(ShopGroup).filter(ShopGroup.id == group_id).first()
        if group:
            group.name = name
            session.commit()

    @staticmethod
    def delete(session: Session, group_id: int) -> None:
        group = session.query(ShopGroup).filter(ShopGroup.id == group_id).first()
        if group:
            session.delete(group)
            session.commit()


class ShopGroupAssignDAO:
    @staticmethod
    def get_assignments(session: Session) -> dict[str, int]:
        from backend.models.shop import Shop
        assigns = {}
        shops = session.query(Shop).filter(Shop.group_id.isnot(None)).all()
        for shop in shops:
            if shop.group_id:
                assigns[shop.shop_key] = shop.group_id
        return assigns

    @staticmethod
    def assign(session: Session, shop_key: str, group_id: int) -> None:
        from backend.models.shop import Shop
        shop = session.query(Shop).filter(Shop.shop_key == shop_key).first()
        if shop:
            shop.group_id = group_id
            session.commit()

    @staticmethod
    def delete_by_group(session: Session, group_id: int) -> None:
        from backend.models.shop import Shop
        session.query(Shop).filter(Shop.group_id == group_id).update(
            {"group_id": None}
        )
        session.commit()