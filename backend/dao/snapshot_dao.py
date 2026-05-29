from sqlalchemy.orm import Session

from models.snapshot import Snapshot


class SnapshotDAO:
    @staticmethod
    def get_by_shop(session: Session, shop_key: str) -> list[Snapshot]:
        return (
            session.query(Snapshot)
            .filter(Snapshot.shop_key == shop_key)
            .order_by(Snapshot.captured_at)
            .all()
        )

    @staticmethod
    def create_or_update(session: Session, data: dict) -> Snapshot:
        snapshot = session.query(Snapshot).filter(
            Snapshot.snapshot_id == data["snapshotId"]
        ).first()
        if snapshot:
            snapshot.shop_key = data["shopKey"]
            snapshot.captured_at = data["capturedAt"]
            snapshot.scan_status = data.get("scanStatus", "completed")
            snapshot.status_message = data.get("statusMessage")
            snapshot.scan_limit = data.get("scanLimit")
            snapshot.detail_interval = data.get("detailInterval", 0)
            snapshot.item_count = data.get("itemCount", 0)
        else:
            snapshot = Snapshot(
                snapshot_id=data["snapshotId"],
                shop_key=data["shopKey"],
                captured_at=data["capturedAt"],
                scan_status=data.get("scanStatus", "completed"),
                status_message=data.get("statusMessage"),
                scan_limit=data.get("scanLimit"),
                detail_interval=data.get("detailInterval", 0),
                item_count=data.get("itemCount", 0),
            )
            session.add(snapshot)
        session.commit()
        session.refresh(snapshot)
        return snapshot
