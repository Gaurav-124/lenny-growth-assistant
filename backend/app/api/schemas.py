import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    user_id: str = "anonymous"
    title: str | None = None


class SessionResponse(BaseModel):
    id: uuid.UUID
    user_id: str
    title: str | None
    created_at: datetime


class MessageResponse(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    citations: list[dict]
    provider: str | None
    model: str | None
    created_at: datetime


class SessionDetailResponse(SessionResponse):
    messages: list[MessageResponse]


class ChatRequest(BaseModel):
    session_id: uuid.UUID
    message: str = Field(min_length=1, max_length=8000)
    mode: Literal["chat", "ship_30_30"] = "chat"


class ChatResponse(BaseModel):
    message: MessageResponse
    grounded: bool


class ArtifactCreateRequest(BaseModel):
    session_id: uuid.UUID
    type: Literal["markdown", "html"]
    title: str
    instructions: str = Field(min_length=1, max_length=2000)


class ArtifactResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    type: str
    title: str
    content: str
    created_at: datetime


class ErrorDetail(BaseModel):
    code: str
    message: str
    detail: str | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
