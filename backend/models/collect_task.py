from sqlalchemy import Column, Integer, String

from backend.models.base import Base


class CollectTask(Base):
    __tablename__ = "collect_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, unique=True, nullable=False, index=True)
    target_kind = Column(String, nullable=False)
    target_id = Column(String)
    payload = Column(String)
    status = Column(String, default="queued")
    progress = Column(Integer, default=0)
    message = Column(String)
    created_at = Column(String)
    updated_at = Column(String)
