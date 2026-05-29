from sqlalchemy import Column, Integer, String, UniqueConstraint

from models.base import Base


class ItemRecord(Base):
    __tablename__ = "item_records"
    __table_args__ = (UniqueConstraint("item_id", "snapshot_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String, nullable=False)
    snapshot_id = Column(Integer, nullable=False)
    captured_at = Column(String, nullable=False)
    want_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    want_delta = Column(Integer, default=0)
    view_delta = Column(Integer, default=0)
