from sqlalchemy import Column, Integer, String, UniqueConstraint

from models.base import Base


class ShopGroup(Base):
    __tablename__ = "shop_groups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)


class ShopGroupAssign(Base):
    __tablename__ = "shop_group_assign"
    __table_args__ = (UniqueConstraint("shop_key", "group_id"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    shop_key = Column(String, nullable=False)
    group_id = Column(Integer, nullable=False)
