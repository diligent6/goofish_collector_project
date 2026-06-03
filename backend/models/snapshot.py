from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_id = Column(String, unique=True)
    shop_key = Column(String, nullable=False)
    captured_at = Column(String, nullable=False)
    scan_status = Column(String, default="completed")
    status_message = Column(String)
    scan_limit = Column(String)
    detail_interval = Column(Integer, default=0)
    item_count = Column(Integer, default=0)
    on_sale_count = Column(Integer, default=0)
    task_id = Column(String)
