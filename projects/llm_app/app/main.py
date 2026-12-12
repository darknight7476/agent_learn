from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import get_logger, setup_logging  # noqa: E402 — setup_logging 必须先于业务模块导入

setup_logging(settings.LOG_LEVEL)

from app.api import chat, conversations, users  # noqa: E402 — setup_logging 必须先于业务模块导入，保证所有日志走统一格式
from app.db.database import lifespan  # noqa: E402 — 同上

logger = get_logger(__name__)
app = FastAPI(
    title="Agent Backend",
    description="Agent Chat API",
    version="1.0.0",
    lifespan=lifespan,
)

# 注册路由
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(users.router)


@app.get("/")
async def root():
    return {"message": "Agent Backend is running"}


@app.exception_handler(Exception)
async def global_handler(request, exc):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
