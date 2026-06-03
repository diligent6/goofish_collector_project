from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String, unique=True, nullable=False)
    item_key = Column(String, nullable=False)
    item_url = Column(String)
    title = Column(String)
    want_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    shop_key = Column(String, nullable=False)
    group_id = Column(Integer)