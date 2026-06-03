from sqlalchemy.orm import Session

from backend.models.item_group import ItemGroup


class ItemGroupDAO:
    @staticmethod
    def get_all(session: Session) -> list[ItemGroup]:
        return session.query(ItemGroup).order_by(ItemGroup.name).all()

    @staticmethod
    def get_by_id(session: Session, group_id: int) -> ItemGroup | None:
        return session.query(ItemGroup).filter(ItemGroup.id == group_id).first()

    @staticmethod
    def get_by_name(session: Session, name: str) -> ItemGroup | None:
        return session.query(ItemGroup).filter(ItemGroup.name == name).first()

    @staticmethod
    def create(session: Session, name: str) -> ItemGroup:
        group = ItemGroup(name=name)
        session.add(group)
        session.commit()
        session.refresh(group)
        return group

    @staticmethod
    def update(session: Session, group_id: int, name: str) -> None:
        group = session.query(ItemGroup).filter(ItemGroup.id == group_id).first()
        if group:
            group.name = name
            session.commit()

    @staticmethod
    def delete(session: Session, group_id: int) -> None:
        group = session.query(ItemGroup).filter(ItemGroup.id == group_id).first()
        if group:
            session.delete(group)
            session.commit()


class ItemGroupAssignDAO:
    """商品分组分配 — 同时支持 items 和 manual_items 两张表。"""

    @staticmethod
    def get_assignments(session: Session) -> dict[str, int]:
        """合并返回 items 和 manual_items 两表中所有非空的分组分配。"""
        from backend.models.item import Item
        from backend.models.manual_item import ManualItem

        assigns: dict[str, int] = {}

        # 从 items 表读取
        for item in session.query(Item).filter(Item.group_id.isnot(None)).all():
            if item.group_id:
                assigns[item.item_id] = item.group_id

        # 从 manual_items 表读取（同名 item_id 以 manual_items 为准）
        for item in session.query(ManualItem).filter(ManualItem.group_id.isnot(None)).all():
            if item.group_id:
                assigns[item.item_id] = item.group_id

        return assigns

    @staticmethod
    def assign(session: Session, item_id: str, group_id: int | None) -> None:
        """更新指定商品的 group_id — 同时写 items 和 manual_items 两张表。"""
        from backend.models.item import Item
        from backend.models.manual_item import ManualItem

        session.query(Item).filter(Item.item_id == item_id).update({"group_id": group_id})
        session.query(ManualItem).filter(ManualItem.item_id == item_id).update({"group_id": group_id})
        session.commit()

    @staticmethod
    def delete_by_group(session: Session, group_id: int) -> None:
        """将某分组下所有商品的 group_id 置为 None（items + manual_items）。"""
        from backend.models.item import Item
        from backend.models.manual_item import ManualItem

        session.query(Item).filter(Item.group_id == group_id).update({"group_id": None})
        session.query(ManualItem).filter(ManualItem.group_id == group_id).update({"group_id": None})
        session.commit()