from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class ShopBatch(Base):
    __tablename__ = "shop_batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(String, unique=True, nullable=False)
    shop_key = Column(String, nullable=False)
    created_at = Column(String)
