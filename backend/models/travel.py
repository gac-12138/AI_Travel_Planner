from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class POI(BaseModel):
    id: str
    name: str
    name_en: str | None = None
    district: str
    type: str
    category: str
    description: str
    tags: list[str] = Field(default_factory=list)
    recommended_time: list[str] = Field(default_factory=list)
    duration_minutes: int = 90
    indoor: bool = False
    budget_level: str = "medium"
    lat: float | None = None
    lng: float | None = None


class RagFilters(BaseModel):
    district: str | None = None
    type: str | None = None
    category: str | None = None
    budget_level: str | None = None
    indoor: bool | None = None
    recommended_time: str | None = None


class RagSearchRequest(BaseModel):
    query: str = ""
    top_k: int = Field(default=8, ge=1, le=50)
    filters: RagFilters = Field(default_factory=RagFilters)


class RagSearchItem(BaseModel):
    poi: POI
    score: float
    matched_fields: list[str] = Field(default_factory=list)


class RagSearchResponse(BaseModel):
    count: int
    total: int
    items: list[RagSearchItem]


class TravelPlanRequest(BaseModel):
    destination: str = "首尔"
    days: int = Field(default=3, ge=1, le=14)
    budget_level: str | None = Field(default=None, description="low / medium / high")
    interests: list[str] = Field(default_factory=list)
    travel_style: str | None = Field(default=None, description="如：文化、美食、亲子、购物、夜景")
    pace: str = Field(default="balanced", description="relaxed / balanced / intensive")
    start_date: str | None = None
    notes: str | None = None
    avoid_ids: list[str] = Field(default_factory=list)


class ItinerarySlot(BaseModel):
    label: str
    title: str
    description: str
    poi: POI | None = None
    duration_minutes: int = 90
    reason: str = ""
    guide: str = ""
    transition_hint: str = ""


class ItineraryDay(BaseModel):
    day: int
    title: str
    focus_districts: list[str] = Field(default_factory=list)
    weather: str | None = None
    slots: list[ItinerarySlot] = Field(default_factory=list)
    total_duration_minutes: int = 0


class ItineraryResponse(BaseModel):
    destination: str
    days: list[ItineraryDay]
    summary: str
    matched_pois: list[POI] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    source: str = "local_rag_rules"
    metadata: dict[str, Any] = Field(default_factory=dict)


class AdjustItineraryRequest(BaseModel):
    itinerary: ItineraryResponse
    feedback: str
    budget_level: str | None = None
    active_day: int | None = None


class AssistantMessage(BaseModel):
    role: str = "user"
    content: str | None = None
    text: str | None = None


class AssistantChatRequest(BaseModel):
    itinerary: ItineraryResponse
    message: str
    history: list[AssistantMessage] = Field(default_factory=list)
    budget_level: str | None = None


class AssistantChatResponse(BaseModel):
    reply: str
    provider: str
    model: str | None = None
    configured: bool
    adjusted_itinerary: ItineraryResponse | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ImagePromptRequest(BaseModel):
    itinerary: ItineraryResponse
    style: str = "清新旅行海报"
    language: str = "zh-CN"
    scope: str = Field(default="trip", description="trip / day")
    day: int | None = None


class ImagePromptResponse(BaseModel):
    prompt: str
    provider: str = "local_prompt_builder"
    minimax_parse_status: str = "not_configured"
    metadata: dict[str, Any] = Field(default_factory=dict)


class ImageGenerationRequest(ImagePromptRequest):
    size: str = "1024x1792"


class ImageGenerationResponse(BaseModel):
    status: str
    prompt: str
    image_url: str | None = None
    image_base64: str | None = None
    provider: str = "minimax_image_generation"
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)
