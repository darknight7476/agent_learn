"""
会话接口
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db, get_redis
from app.schemas.conversation import (
    RequestConversation,
    RequestQueryMessage,
    RequestUser,
    ResponseQueryMessage,
)
from app.service.cache_service import CacheService
from app.service.db_curd import (
    create_conversation,
    create_user,
    get_conversation_messages,
)

router = APIRouter()


@router.post("/user")
async def api_create_user(
    information: Annotated[RequestUser, Query()], db: AsyncSession = Depends(get_db)
):
    return await create_user(
        db=db, user_name=information.user_name, user_email=information.user_email
    )


@router.post("/conversations")
async def api_create_conversation(
    information: RequestConversation, db: AsyncSession = Depends(get_db)
):
    return await create_conversation(
        db=db, user_id=information.user_id, title=information.title
    )


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[ResponseQueryMessage],
)
async def query_messages(
    conversation_id: int,
    query: Annotated[RequestQueryMessage, Query()],
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_redis),
):
    message, _ = await get_conversation_messages(
        db=db,
        cache=CacheService(cache),
        conversation_id=conversation_id,
        user_id=query.user_id,
        limit=query.limit,
        offset=query.offset,
        expire=query.expire,
    )
    return message
