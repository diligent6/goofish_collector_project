from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database import startup_init
from routers import analysis_router, shops_router, groups_router, ingest_router

app = FastAPI(
    title="闲鱼商品监控 API",
    description="提供商品数据采集、分析和可视化服务",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(analysis_router)
app.include_router(shops_router)
app.include_router(groups_router)
app.include_router(ingest_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc) or "Internal Server Error"},
    )


@app.on_event("startup")
def on_startup():
    startup_init()


@app.get("/", include_in_schema=False)
def root():
    return {"message": "闲鱼商品监控 API", "docs": "/docs", "redoc": "/redoc"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765)
