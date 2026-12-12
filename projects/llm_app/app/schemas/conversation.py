"""
会话数据格式
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RequestUser(BaseModel):
    user_name: str
    user_email: str


class RequestConversation(BaseModel):
    user_id: int
    title: str


class RequestQueryMessage(BaseModel):
    user_id: int
    limit: int = 50
    offset: int = 0
    expire: int = 300


class ResponseQueryMessage(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
