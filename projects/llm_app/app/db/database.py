"""
数据库连接管理
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# postgresql
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=5,
    max_overflow=10,
)

Session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# redis
redis_client: aioredis.Redis | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动阶段：yield 之前的所有代码在这里执行
    global redis_client
    # redis
    redis_client = aioredis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        max_connections=20,
    )

    yield  # ← 应用在此处运行，接收并处理所有请求

    # 关闭阶段：yield 之后的所有代码在这里执行
    if redis_client is not None:
        await redis_client.aclose()  # 应用关闭时释放连接池
    await engine.dispose()  # 应用关闭时一次性排空连接池


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with Session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_redis() -> aioredis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis pool not initialized (lifespan not run?)")
    return redis_client
