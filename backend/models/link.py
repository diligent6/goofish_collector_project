from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class ShopLink(Base):
    __tablename__ = "shop_links"

    id = Column(String, primary_key=True)
    url = Column(String, nullable=False)
    note = Column(String)
    last_status = Column(String, default="idle")
    last_run_at = Column(String)
    created_at = Column(String)
    shop_key = Column(String)


class ItemLink(Base):
    __tablename__ = "item_links"

    id = Column(String, primary_key=True)
    url = Column(String, nullable=False)
    note = Column(String)
    last_status = Column(String, default="idle")
    created_at = Column(String)
