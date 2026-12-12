from uuid import uuid4

from app.db.pg_model import Conversations
from app.service.db_curd import (
    count_messages,
    create_conversation,
    create_messages,
    create_user,
    delete_conversation,
    get_conversation_messages,
    get_user_all_conversation,
)


async def test_cascade_delete(db, cache, maker):
    """级联删除主流程：会话删除 → 消息级联清零"""
    #  创建用户
    user = await create_user(
        db, f"alice_{uuid4().hex[:8]}", f"alice_{uuid4().hex[:8]}@example.com"
    )

    #  创建两个会话
    c1 = await create_conversation(db, user.id, "会话一")
    c2 = await create_conversation(db, user.id, "会话二")

    #  第一个会话插入 3 条消息
    await create_messages(db, c1.id, "user", "你好")
    await create_messages(db, c1.id, "assistant", "你好，有什么可以帮你？")
    await create_messages(db, c1.id, "user", "帮我写一首关于秋天的诗")

    #  查询该用户所有会话
    convs = await get_user_all_conversation(db, user.id)
    assert len(convs) == 2

    result, _ = await get_conversation_messages(
        db, cache=cache, conversation_id=c1.id, user_id=user.id
    )
    assert result is not None

    #  删除一个会话
    ok = await delete_conversation(db, c1.id)
    assert ok

    #  验证级联删除
    async with maker() as db:
        remaining = await count_messages(db, c1.id)
        conv_still = await db.get(Conversations, c1.id)
        c2_still = await db.get(Conversations, c2.id)

    assert conv_still is None
    assert remaining == 0
    assert c2_still is not None
