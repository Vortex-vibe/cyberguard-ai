"""Pydantic request schemas (responses are plain dicts per API contract)."""
from __future__ import annotations

from typing import Any

from typing import Annotated

from pydantic import BaseModel, Field

# Basic email shape validation.
EmailAddress = Annotated[
    str, Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=320)
]


class RegisterIn(BaseModel):
    email: EmailAddress
    password: str = Field(min_length=8)
    full_name: str = ""


class LoginIn(BaseModel):
    email: EmailAddress
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class ProfilePatch(BaseModel):
    full_name: str | None = None


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


class PredictIn(BaseModel):
    features: dict[str, Any]


class EventPatch(BaseModel):
    status: str


class InvestigationIn(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    severity: str = "medium"
    session_id: int | None = None
    recommendations: str = ""


class InvestigationPatch(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    severity: str | None = None
    recommendations: str | None = None


class NoteIn(BaseModel):
    body: str = Field(min_length=1)


class AttachIn(BaseModel):
    session_id: int


class ChatHistoryItem(BaseModel):
    role: str = Field(pattern="^(user|assistant|model)$")
    content: str = Field(min_length=1, max_length=4000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    session_id: int | None = None
    investigation_id: int | None = None
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=10)


class AnomalyConfigIn(BaseModel):
    contamination: float = Field(gt=0.0, lt=0.5)


class ReportIn(BaseModel):
    session_id: int
    format: str = Field(pattern="^(pdf|docx)$")
    title: str | None = None


class AdminUserPatch(BaseModel):
    role: str | None = None
    is_active: bool | None = None
