from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.catalog.schemas import Modality
from app.sources.schemas import CanonicalSlug


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    modalities: list[Modality] = Field(default_factory=list, max_length=3)
    model_slugs: list[CanonicalSlug] = Field(default_factory=list, max_length=4)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)
    language: Literal["es", "en"] = "es"
    filters: Filters = Field(default_factory=Filters)
    as_of: date | None = None


class Citation(BaseModel):
    id: str
    title: str
    url: str
    locator: str
    published_at: date | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    status: Literal["answered", "partial", "insufficient_evidence"]
    missing_data: list[str] = Field(default_factory=list)
    data_as_of: date | None
    mode: Literal["extractive", "gemini"] = "extractive"
    provider_notice: Literal["provider_unavailable"] | None = None
