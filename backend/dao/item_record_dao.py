from sqlalchemy.orm import Session

from models.item_record import ItemRecord


class ItemRecordDAO:
    @staticmethod
    def get_by_item(session: Session, item_id: str) -> list[ItemRecord]:
        return (
            session.query(ItemRecord)
            .filter(ItemRecord.item_id == item_id)
            .order_by(ItemRecord.captured_at)
            .all()
        )

    @staticmethod
    def get_by_snapshot(session: Session, snapshot_id: int) -> list[ItemRecord]:
        return (
            session.query(ItemRecord)
            .filter(ItemRecord.snapshot_id == snapshot_id)
            .all()
        )

    @staticmethod
    def create_or_update(session: Session, data: dict) -> ItemRecord:
        record = session.query(ItemRecord).filter(
            ItemRecord.item_id == data["itemId"],
            ItemRecord.snapshot_id == data["snapshotId"],
        ).first()
        if record:
            record.captured_at = data["capturedAt"]
            record.want_count = data.get("wantCount", 0)
            record.view_count = data.get("viewCount", 0)
            record.want_delta = data.get("wantDelta", 0)
            record.view_delta = data.get("viewDelta", 0)
        else:
            record = ItemRecord(
                item_id=data["itemId"],
                snapshot_id=data["snapshotId"],
                captured_at=data["capturedAt"],
                want_count=data.get("wantCount", 0),
                view_count=data.get("viewCount", 0),
                want_delta=data.get("wantDelta", 0),
                view_delta=data.get("viewDelta", 0),
            )
            session.add(record)
        session.commit()
        session.refresh(record)
        return record
