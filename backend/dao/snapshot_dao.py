from typing import Optional

from sqlalchemy.orm import Session

from backend.models.snapshot import Snapshot


class SnapshotDAO:
    @staticmethod
    def get_by_shop(session: Session, shop_key: str) -> list[Snapshot]:
        return session.query(Snapshot).filter(
            Snapshot.shop_key == shop_key
        ).order_by(Snapshot.captured_at).all()

    @staticmethod
    def get_by_id(session: Session, snapshot_id: str) -> Snapshot | None:
        return session.query(Snapshot).filter(Snapshot.snapshot_id == snapshot_id).first()

    @staticmethod
    def get_by_task(session: Session, task_id: str) -> list[Snapshot]:
        return session.query(Snapshot).filter(Snapshot.task_id == task_id).all()

    @staticmethod
    def delete_by_shop(session: Session, shop_key: str) -> list[int]:
        """删除指定店铺的所有快照，返回被删快照的 id 列表（供级联删 item_records 用）。"""
        snapshots = session.query(Snapshot).filter(Snapshot.shop_key == shop_key).all()
        ids = [s.id for s in snapshots]
        for s in snapshots:
            session.delete(s)
        session.flush()
        return ids

    @staticmethod
    def delete_by_shop_keys(session: Session, shop_keys: list[str]) -> list[int]:
        """批量删除多个店铺的所有快照。"""
        snapshots = session.query(Snapshot).filter(Snapshot.shop_key.in_(shop_keys)).all()
        ids = [s.id for s in snapshots]
        for s in snapshots:
            session.delete(s)
        session.flush()
        return ids

    @staticmethod
    def delete_by_task(session: Session, task_id: str) -> list[str]:
        """删除指定 task 的所有快照，返回被删的快照 ID 列表（供级联删除 item_records 用）。"""
        snapshots = session.query(Snapshot).filter(Snapshot.task_id == task_id).all()
        snapshot_ids = [s.id for s in snapshots]
        for s in snapshots:
            session.delete(s)
        session.flush()
        return snapshot_ids