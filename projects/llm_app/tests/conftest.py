import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from types import SimpleNamespace

import pytest
import redis.asyncio as aioredis
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.logging import get_logger
from app.db.pg_model import Base
from app.main import app
from app.service.cache_service import CacheService

logger = get_logger(__name__)


@pytest.fixture
def client():
    """每个测试函数拿到一个独立的 TestClient"""
    with TestClient(app) as test_client:  # with 触发 lifespan → redis pool 初始化
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
async def cache():
    """真实 Redis（容器），每个测试独立 key 前缀避免互污"""
    client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    yield CacheService(client)
    keys = [k async for k in client.scan_iter(match="t:*")]
    if keys:
        await client.delete(*keys)
    await client.aclose()


@pytest.fixture
async def db():
    """真库 session，测试后清理自己造的数据"""
    engine = create_async_engine(settings.DATABASE_URL)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    logger.info("开始创建数据库")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with maker() as session:
        logger.info("异步数据库表创建成功！")
        yield session
    # teardown：只清数据，不动表结构
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(text(f"DELETE FROM {table.name}"))
    await engine.dispose()


@pytest.fixture
def maker():
    return async_sessionmaker(
        create_async_engine(settings.DATABASE_URL),
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def fake_call_deepseek(messages, **kwargs):
    """形状精确匹配消费端：result.choices[0].message.content（字符串）"""
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="mock测试结果"  # 顶层就是字符串，消费端拿到的直接可用
                )
            )
        ]
    )


@pytest.fixture
def mock_llm(monkeypatch):
    """把 chat_service 模块里的 call_deepseek 名字替换为假函数"""
    monkeypatch.setattr(  # 三个参数：目标模块路径 / 替换的名字 / 假对象
        "app.service.chat_service.call_deepseek", fake_call_deepseek
    )
