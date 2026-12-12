"""
聊天数据格式

"""

from typing import Literal

from pydantic import BaseModel, Field


# chat-v1 已弃用
# 请求和响应模型实现
class ChatMessage(BaseModel):
    role: Literal["user", "system", "assistant"]
    content: str


class ChatRequest(BaseModel):
    model: str
    messages: list[ChatMessage]
    max_tokens: int = Field(default=1024, gt=0)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    thinking: dict = Field(default={"type": "disabled"})


class ChatResponse(BaseModel):
    model: str
    content: str
    usage_token: int | None = None


class ChatRequest_History(BaseModel):
    user_id: int
    conversation_id: int
    messages: str
    stream: bool = Field(default=False)


class ChatResponse_History(BaseModel):
    conversation_id: int
    user_message_id: int
    assistant_message_id: int
    reply: str
