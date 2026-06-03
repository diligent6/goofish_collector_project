"""FastAPI 后端入口。

支持两种启动方式：
    python main.py                   # 从 backend 目录
    python -m backend.main           # 从项目根目录
"""

from __future__ import annotations

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import startup_init
from backend.routers import (
    collect_router,
    analysis_router,
    item_groups_router,
    shop_groups_router,
    shops_router,
    settings_router,
    utils_router,
    analytics_items_router,
)

app = FastAPI(title="闲鱼采集分析系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(collect_router)
app.include_router(analysis_router)
app.include_router(item_groups_router)
app.include_router(shop_groups_router)
app.include_router(shops_router)
app.include_router(settings_router)
app.include_router(utils_router)
app.include_router(analytics_items_router)


@app.on_event("startup")
def on_startup():
    startup_init()


@app.get("/api/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8765, reload=True)
