from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    prompt: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class LLMResponse(BaseModel):
    response: str
    model: str
    success: bool


from typing import Literal

from pydantic import BaseModel, Field


class LLMRequest(BaseModel):
    prompt: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class LLMResponse(BaseModel):
    response: str
    model: str
    success: bool


class ClassifyRequest(BaseModel):
    text: str = Field(min_length=1)


class ClassifyResponse(BaseModel):
    label: Literal["incident", "question", "feedback", "other"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1)
