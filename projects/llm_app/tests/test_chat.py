from uuid import uuid4

from openai import OpenAIError

from app.service.db_curd import create_conversation, create_user


async def test_chat_success(client, mock_llm, db):
    """正常聊天：模型调用被 Mock，落库/缓存逻辑真实执行"""
    user = await create_user(
        db, f"chat_{uuid4().hex[:8]}", f"chat_{uuid4().hex[:8]}@example.com"
    )
    conv = await create_conversation(db, user.id, "聊天测试")
    response = client.post(
        "/chat/history/chat",
        json={
            "user_id": user.id,
            "conversation_id": conv.id,
            "messages": "你好",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "mock测试结果"


def test_chat_missing_field(client, mock_llm):
    """缺字段 → 422"""
    response = client.post(
        "/chat/history/chat",
        json={
            "user_id": 1,
            "conversation_id": 2,
        },
    )  # 故意缺 message 字段
    assert response.status_code == 422


async def test_chat_model_down(client, monkeypatch, db):
    """模型抛 OpenAIError → 接口应返回 502 而不是崩溃（对应你代码第 94 行的异常处理）"""

    user = await create_user(
        db, f"chat_{uuid4().hex[:8]}", f"chat_{uuid4().hex[:8]}@example.com"
    )
    conv = await create_conversation(db, user.id, "聊天测试")

    def broken_llm(messages, **kwargs):
        raise OpenAIError("模拟 API 宕机")

    monkeypatch.setattr("app.service.chat_service.call_deepseek", broken_llm)
    response = client.post(
        "/chat/history/chat",
        json={
            "user_id": user.id,
            "conversation_id": conv.id,
            "messages": "你好",
        },
    )  # 正常入参
    assert response.status_code == 502
