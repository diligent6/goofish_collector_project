from typing import Optional

from sqlalchemy.orm import Session

from backend.models.manual_item import ManualItem
from backend.models.manual_item_record import ManualItemRecord


class ManualItemDAO:
    @staticmethod
    def get_all(session: Session) -> list[ManualItem]:
        return session.query(ManualItem).order_by(ManualItem.last_collected_at.desc()).all()

    @staticmethod
    def get_by_id(session: Session, item_id: str) -> Optional[ManualItem]:
        return session.query(ManualItem).filter(ManualItem.item_id == item_id).first()

    @staticmethod
    def create(session: Session, item_id: str, item_url: str, group_id: int | None = None) -> ManualItem:
        """创建一条新的 manual_item，默认 first_collected_at / last_collected_at 均为 NULL → 未采集状态"""
        item = ManualItem(
            item_id=item_id,
            item_url=item_url,
            title="",
            want_count=0,
            view_count=0,
            first_collected_at=None,
            last_collected_at=None,
            group_id=group_id,
        )
        session.add(item)
        session.commit()
        session.refresh(item)
        return item

    @staticmethod
    def update(session: Session, item_id: str, data: dict) -> Optional[ManualItem]:
        item = session.query(ManualItem).filter(ManualItem.item_id == item_id).first()
        if not item:
            return None
        if "url" in data:
            item.item_url = data["url"]
        if "note" in data:
            item.note = data["note"]
        if "group_id" in data:
            item.group_id = data["group_id"]
        session.commit()
        return item

    @staticmethod
    def delete(session: Session, item_id: str) -> bool:
        item = session.query(ManualItem).filter(ManualItem.item_id == item_id).first()
        if not item:
            return False
        session.delete(item)
        # 同时删除关联的记录
        session.query(ManualItemRecord).filter(
            ManualItemRecord.item_id == item_id
        ).delete()
        session.commit()
        return True

    @staticmethod
    def clear_all_current_batch(session: Session) -> None:
        """将所有商品的 is_current_batch 置为 False（清空上一次批次标记）"""
        session.query(ManualItem).update({ManualItem.is_current_batch: False})
        session.commit()

    @staticmethod
    def mark_current_batch(session: Session, item_ids: list[str]) -> None:
        """将指定商品列表标记为本次采集批次"""
        session.query(ManualItem).filter(ManualItem.item_id.in_(item_ids)).update(
            {ManualItem.is_current_batch: True},
            synchronize_session=False,
        )
        session.commit()

    @staticmethod
    def batch_delete(session: Session, item_ids: list[str]) -> dict:
        deleted = 0
        failed = 0
        for item_id in item_ids:
            if ManualItemDAO.delete(session, item_id):
                deleted += 1
            else:
                failed += 1
        return {"deleted": deleted, "failed": failed}


class ManualItemRecordDAO:
    @staticmethod
    def get_by_item(session: Session, item_id: str) -> list[ManualItemRecord]:
        return session.query(ManualItemRecord).filter(
            ManualItemRecord.item_id == item_id
        ).order_by(ManualItemRecord.captured_at.desc()).all()
