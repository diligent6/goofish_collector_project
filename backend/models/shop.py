from sqlalchemy import Column, Integer, String, Boolean

from backend.models.base import Base


class Shop(Base):
    __tablename__ = "shops"

    id = Column(Integer, primary_key=True, autoincrement=True)
    shop_key = Column(String, unique=True, nullable=False)
    shop_identity = Column(String)
    shop_url = Column(String)
    shop_name = Column(String)
    shop_name_customized = Column(Integer, default=0)
    created_at = Column(String)
    updated_at = Column(String)
    last_scan_at = Column(String)
    last_scan_status = Column(String)
    snapshot_count = Column(Integer, default=0)
    item_count = Column(Integer, default=0)
    is_current_batch = Column(Boolean, default=False)
    group_id = Column(Integer)
    scan_limit = Column(Integer, nullable=True)
    on_sale_count = Column(Integer, default=0)
