import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from models.base import Base
from models.shop_group import ShopGroup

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


def startup_init() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _ensure_default_group()


def _ensure_default_group() -> None:
    session = SessionLocal()
    try:
        exists = session.query(ShopGroup).filter(ShopGroup.name == "未分组").first()
        if not exists:
            session.add(ShopGroup(name="未分组"))
            session.commit()
    finally:
        session.close()
