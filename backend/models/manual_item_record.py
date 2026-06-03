from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class ManualItemRecord(Base):
    __tablename__ = "manual_item_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String, nullable=False)
    captured_at = Column(String, nullable=False)
    want_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    want_delta = Column(Integer, default=0)
    view_delta = Column(Integer, default=0)
