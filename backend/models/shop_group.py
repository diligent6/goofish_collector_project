from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class ShopGroup(Base):
    __tablename__ = "shop_groups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)
