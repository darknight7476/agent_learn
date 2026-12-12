import json
import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


def conversation_message_key(conversation_id: int) -> str:
    return f"conversation:{conversation_id}:messages"


class CacheService:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def get(self, key: str) -> list[dict] | None:
        try:
            value = await self.redis.get(key)
            if value is None:
                return None
            return json.loads(value)
        except RedisError:
            logger.exception("缓存读取失败，降级为查数据库: key=%s", key)
            return None

    async def set(self, key: str, value: list[dict], expire: int = 300):
        try:
            await self.redis.set(
                key,
                json.dumps(value, ensure_ascii=False),
                ex=expire,
            )
        except RedisError:
            logger.exception("缓存设置失败: key=%s", key)

    async def delete(self, key: str):
        try:
            await self.redis.delete(key)
        except RedisError:
            logger.exception("删除失败: key=%s", key)
