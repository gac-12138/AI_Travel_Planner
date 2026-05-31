from __future__ import annotations

from fastapi import APIRouter

from backend.models.travel import AdjustItineraryRequest, ItineraryResponse, TravelPlanRequest
from backend.services.itinerary_service import ItineraryService


router = APIRouter(prefix="/api/travel", tags=["travel"])
itinerary_service = ItineraryService()


@router.post("/plan", response_model=ItineraryResponse)
def create_plan(request: TravelPlanRequest) -> ItineraryResponse:
    return itinerary_service.create_plan(request)


@router.post("/adjust", response_model=ItineraryResponse)
def adjust_plan(request: AdjustItineraryRequest) -> ItineraryResponse:
    return itinerary_service.adjust_plan(request)
