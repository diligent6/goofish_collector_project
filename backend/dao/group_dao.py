from sqlalchemy.orm import Session

from models.shop_group import ShopGroup, ShopGroupAssign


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
    def update(session: Session, group_id: int, name: str) -> bool:
        group = session.query(ShopGroup).filter(ShopGroup.id == group_id).first()
        if not group:
            return False
        group.name = name
        session.commit()
        return True

    @staticmethod
    def delete(session: Session, group_id: int) -> bool:
        group = session.query(ShopGroup).filter(ShopGroup.id == group_id).first()
        if not group:
            return False
        session.delete(group)
        session.commit()
        return True


class ShopGroupAssignDAO:
    @staticmethod
    def get_assignments(session: Session) -> dict[str, int]:
        rows = session.query(ShopGroupAssign).all()
        result: dict[str, int] = {}
        for row in rows:
            try:
                result[row.shop_key] = int(row.group_id)
            except (TypeError, ValueError):
                continue
        return result

    @staticmethod
    def assign(session: Session, shop_key: str, group_id: int) -> None:
        try:
            gid_int = int(group_id)
        except (TypeError, ValueError):
            return
        existing = session.query(ShopGroupAssign).filter(
            ShopGroupAssign.shop_key == shop_key
        ).first()
        if existing:
            existing.group_id = gid_int
        else:
            session.add(ShopGroupAssign(shop_key=shop_key, group_id=gid_int))
        session.commit()

    @staticmethod
    def unassign(session: Session, shop_key: str) -> None:
        session.query(ShopGroupAssign).filter(
            ShopGroupAssign.shop_key == shop_key
        ).delete()
        session.commit()

    @staticmethod
    def reassign_group(session: Session, from_group_id: int, to_group_id: int) -> None:
        from_int = int(from_group_id)
        to_int = int(to_group_id)
        # Use raw SQL-equivalent string match to catch legacy string-typed rows
        rows = session.query(ShopGroupAssign).all()
        for row in rows:
            try:
                if int(row.group_id) == from_int:
                    row.group_id = to_int
            except (TypeError, ValueError):
                continue
        session.commit()

    @staticmethod
    def delete_by_group(session: Session, group_id: int) -> None:
        session.query(ShopGroupAssign).filter(
            ShopGroupAssign.group_id == group_id
        ).delete()
        session.commit()
