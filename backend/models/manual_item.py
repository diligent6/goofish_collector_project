from sqlalchemy import Boolean, Column, Integer, String

from backend.models.base import Base


class ManualItem(Base):
    __tablename__ = "manual_items"

    item_id = Column(String, primary_key=True)
    item_url = Column(String)
    title = Column(String)
    want_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    first_collected_at = Column(String)
    last_collected_at = Column(String)
    is_current_batch = Column(Boolean, default=False, nullable=False)
    group_id = Column(Integer, nullable=True)
    note = Column(String, nullable=True)
