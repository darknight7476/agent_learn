"""
聊天业务实现，提供给api接口调用
"""

import asyncio

from openai import AsyncOpenAI, OpenAIError
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ModelCallError
from app.core.logging import get_logger
from app.db.pg_model import Messages
from app.schemas.chat import ChatResponse_History
from app.service.cache_service import CacheService, conversation_message_key
from app.service.db_curd import get_conversation_messages

logger = get_logger(__name__)

client = AsyncOpenAI(
    api_key=settings.DEEPSEEK_API_KEY, base_url=settings.DEEPSEEK_URL, timeout=60
)


async def call_deepseek(
    messages: list,
    max_tokens: int = settings.MAX_TOKEN,
    temperature: float = settings.TEMPERATURE,
    thinking: dict = settings.THINKING,
    model: str = settings.DEFAULT_MODEL,
):
    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
        max_tokens=max_tokens,
        temperature=temperature,
        extra_body={"thinking": thinking},
    )
    return response


async def call_deepseek_stream(
    messages: list,
    max_tokens: int = settings.MAX_TOKEN,
    temperature: float = settings.TEMPERATURE,
    thinking: dict = settings.THINKING,
    model: str = settings.DEFAULT_MODEL,
):
    stream = await client.chat.completions.create(
        model=model,
        messages=messages,
        stream=True,
        max_tokens=max_tokens,
        temperature=temperature,
        extra_body={"thinking": thinking},
    )
    try:
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content, chunk.model
    finally:
        await stream.close()


async def chat_with_history(
    db: AsyncSession,
    cache: CacheService,
    user_id: int,
    conversation_id: int,
    message: str,
    expire: int = 300,
) -> ChatResponse_History:
    key = conversation_message_key(conversation_id)
    # 校验会话归属 —— 这里可以直接复用阶段1的函数拿历史消息，
    #    一次查询同时完成"校验 + 取上下文"，不用查两遍
    messages, conv = await get_conversation_messages(
        db=db, cache=cache, conversation_id=conversation_id, user_id=user_id, expire=300
    )
    # 构造 Messages(role="user", content=message) 加入 session
    conv_message = Messages(
        conversation_id=conversation_id, role="user", content=message
    )
    db.add(conv_message)
    await db.commit()
    # （mock 模型调用）
    try:
        messages_all = [
            *[{"role": msg["role"], "content": msg["content"]} for msg in messages],
            {"role": "user", "content": message},
        ]
        result = await call_deepseek(messages_all)
        content = result.choices[0].message.content

    except (OpenAIError, asyncio.TimeoutError) as e:
        logger.error("模型调用失败: %s", e)  # service 层:记日志(带上下文)
        raise ModelCallError(str(e), e) from e

    assistant_message = Messages(
        conversation_id=conversation_id, role="assistant", content=content
    )
    conv.update_at = func.now()
    db.add(assistant_message)
    await db.commit()
    await cache.delete(key)

    return ChatResponse_History(
        conversation_id=conversation_id,
        user_message_id=conv_message.id,
        assistant_message_id=assistant_message.id,
        reply=content,
    )
