from backend.schemas.base import CamelModel


class CollectTaskResponse(CamelModel):
    """采集任务响应体 — 自动将 snake_case 转为 camelCase。"""
    task_id: str
    status: str
    progress: int = 0
    message: str = ""
