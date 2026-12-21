from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RequestHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    # Keep your existing fields below


# Generate API schemas
class LLMRequest(BaseModel):
    prompt: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class LLMResponse(BaseModel):
    response: str
    model: str
    success: bool


# Classify API schemas
class ClassifyRequest(BaseModel):
    text: str = Field(min_length=1)


class ClassifyResponse(BaseModel):
    label: Literal["incident", "question", "feedback", "other"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1)


# Internal LLM result
@dataclass
class GenerateResult:
    text: str
    input_tokens: int
    output_tokens: int


# Request history API schemas
class RequestHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    request_id: str
    endpoint: str
    model: str
    status: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cost_usd: Decimal
    created_at: datetime


class RequestHistoryResponse(BaseModel):
    items: list[RequestHistoryItem]
    next_cursor: str | None = None
