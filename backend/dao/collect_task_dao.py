from typing import Optional

from sqlalchemy.orm import Session

from backend.models.collect_task import CollectTask


class CollectTaskDAO:
    @staticmethod
    def create(session: Session, task: CollectTask, commit: bool = True) -> CollectTask:
        session.add(task)
        if commit:
            session.commit()
            session.refresh(task)
        else:
            session.flush()
        return task

    @staticmethod
    def get_by_id(session: Session, task_id: str) -> Optional[CollectTask]:
        return session.query(CollectTask).filter(CollectTask.task_id == task_id).first()

    @staticmethod
    def get_all(session: Session) -> list[CollectTask]:
        return session.query(CollectTask).order_by(CollectTask.created_at.desc()).all()

    @staticmethod
    def claim_next_queued(session: Session) -> Optional[CollectTask]:
        task = (
            session.query(CollectTask)
            .filter(CollectTask.status == "queued")
            .order_by(CollectTask.created_at.asc())
            .first()
        )
        if not task:
            return None
        task.status = "running"
        from datetime import datetime
        task.updated_at = datetime.now().isoformat()
        session.commit()
        session.refresh(task)
        return task

    @staticmethod
    def update_progress(session: Session, task_id: str, progress: int, message: Optional[str] = None) -> None:
        task = session.query(CollectTask).filter(CollectTask.task_id == task_id).first()
        if not task:
            return
        task.progress = progress
        if message is not None:
            task.message = message
        from datetime import datetime
        task.updated_at = datetime.now().isoformat()
        session.commit()

    @staticmethod
    def update_status(session: Session, task_id: str, status: str, message: Optional[str] = None, progress: Optional[int] = None) -> None:
        task = session.query(CollectTask).filter(CollectTask.task_id == task_id).first()
        if not task:
            return
        task.status = status
        if message is not None:
            task.message = message
        if progress is not None:
            task.progress = progress
        from datetime import datetime
        task.updated_at = datetime.now().isoformat()
        session.commit()

    @staticmethod
    def delete(session: Session, task_id: str) -> bool:
        """删除指定 task_id 的任务记录。"""
        task = session.query(CollectTask).filter(CollectTask.task_id == task_id).first()
        if not task:
            return False
        session.delete(task)
        session.flush()
        return True
