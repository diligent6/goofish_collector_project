from sqlalchemy.orm import Session

from backend.models.item_record import ItemRecord


class ItemRecordDAO:
    @staticmethod
    def get_by_snapshot(session: Session, snapshot_id: str) -> list[ItemRecord]:
        return session.query(ItemRecord).filter(
            ItemRecord.snapshot_id == snapshot_id
        ).all()

    @staticmethod
    def get_by_item(session: Session, item_id: str) -> list[ItemRecord]:
        return session.query(ItemRecord).filter(
            ItemRecord.item_id == item_id
        ).order_by(ItemRecord.captured_at).all()

    @staticmethod
    def delete_by_snapshot_ids(session: Session, snapshot_ids: list[str]) -> int:
        """删除属于指定快照列表的所有记录，返回删除行数。"""
        deleted = session.query(ItemRecord).filter(
            ItemRecord.snapshot_id.in_(snapshot_ids)
        ).delete(synchronize_session=False)
        session.flush()
        return deleted

    @staticmethod
    def delete_by_item_id(session: Session, item_id: str) -> int:
        """删除指定商品的所有历史记录，返回删除行数。"""
        deleted = session.query(ItemRecord).filter(
            ItemRecord.item_id == item_id
        ).delete(synchronize_session=False)
        session.flush()
        return deleted