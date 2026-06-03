"""SQLAlchemy 数据库连接和会话管理。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from backend.models.base import Base
from backend.models.shop_group import ShopGroup
from backend.models.item_group import ItemGroup
from backend.models.user import User
from backend.models.shop_batch import ShopBatch
from backend.models.manual_item import ManualItem
from backend.models.manual_item_record import ManualItemRecord

_default_db_path = Path(__file__).resolve().parent.parent / "database" / "goofish.db"
DATABASE_PATH = Path(os.environ.get("GOOFISH_DB_PATH", str(_default_db_path)))
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _get_column_names(conn, table: str) -> set[str]:
    result = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    return {row[1] for row in result}


def _migrate_schema() -> None:
    """迁移数据库 schema：新增列等。"""
    with engine.connect() as conn:
        cols = _get_column_names(conn, "manual_items")
        if "group_id" not in cols:
            conn.execute(text("ALTER TABLE manual_items ADD COLUMN group_id INTEGER"))
        if "note" not in cols:
            conn.execute(text("ALTER TABLE manual_items ADD COLUMN note VARCHAR"))
        if "is_current_batch" not in cols:
            conn.execute(text("ALTER TABLE manual_items ADD COLUMN is_current_batch BOOLEAN DEFAULT 0"))

        cols = _get_column_names(conn, "shops")
        if "on_sale_count" not in cols:
            conn.execute(text("ALTER TABLE shops ADD COLUMN on_sale_count INTEGER DEFAULT 0"))
        if "scan_limit" not in cols:
            conn.execute(text("ALTER TABLE shops ADD COLUMN scan_limit INTEGER"))

        cols = _get_column_names(conn, "snapshots")
        if "on_sale_count" not in cols:
            conn.execute(text("ALTER TABLE snapshots ADD COLUMN on_sale_count INTEGER DEFAULT 0"))

        conn.commit()


def startup_init() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _migrate_schema()
