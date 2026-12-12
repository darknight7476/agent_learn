"""
聊天接口
"""

from collections.abc import AsyncIterable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ModelCallError
from app.db.database import get_db, get_redis
from app.schemas.chat import (
    ChatRequest,
    ChatRequest_History,
    ChatResponse,
    ChatResponse_History,
)
from app.service.cache_service import CacheService
from app.service.chat_service import (
    call_deepseek,
    call_deepseek_stream,
    chat_with_history,
)

router = APIRouter()


# chat-v1 未做持久化记录 已弃用
#  实现聊天接口
@router.post("/chat/raw/chat", response_model=ChatResponse)
async def deepseek_chat(messages: ChatRequest, use_mock: None | bool = False):
    try:
        response = await call_deepseek(
            messages=messages.messages,
            max_tokens=messages.max_tokens,
            temperature=messages.temperature,
            thinking=messages.thinking,
            model=messages.model,
        )
        content = response.choices[0].message.content
        return ChatResponse(
            model=response.model,
            content=content,
            usage_token=response.usage.total_tokens,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型调用失败：{str(e)}")


@router.post("/chat/raw/stream", response_class=EventSourceResponse)
async def deepseek_chat_stream(messages: ChatRequest) -> AsyncIterable[ServerSentEvent]:
    try:
        async for piece, model in call_deepseek_stream(
            messages=messages.messages,
            max_tokens=messages.max_tokens,
            temperature=messages.temperature,
            thinking=messages.thinking,
            model=messages.model,
        ):
            result = ChatResponse(model=model, content=piece)
            yield ServerSentEvent(
                raw_data=result.model_dump_json(exclude_none=True),
                event="message",
            )
        yield ServerSentEvent(raw_data="[DONE]")
    except Exception as e:
        yield ServerSentEvent(
            data={"message": f"error: {e}"},
            event="error",
        )


# chat-v2 带历史的chat
@router.post("/chat/history/chat", response_model=ChatResponse_History)
async def deepseek_chat_history(
    messages: ChatRequest_History,
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_redis),
):
    try:
        return await chat_with_history(
            db=db,
            cache=CacheService(cache),
            user_id=messages.user_id,
            conversation_id=messages.conversation_id,
            message=messages.messages,
        )
    except ModelCallError:
        raise HTTPException(502, "模型调用失败请稍后重试")
