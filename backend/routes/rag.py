from __future__ import annotations

from fastapi import APIRouter, Query

from backend.models.travel import POI, RagFilters, RagSearchRequest, RagSearchResponse
from backend.services.rag_service import RAGService


router = APIRouter(prefix="/api/rag", tags=["rag"])
rag_service = RAGService()


@router.get("/pois", response_model=list[POI])
def list_pois(
    district: str | None = None,
    poi_type: str | None = Query(default=None, alias="type"),
    budget_level: str | None = None,
    indoor: bool | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
) -> list[POI]:
    filters = RagFilters(district=district, type=poi_type, budget_level=budget_level, indoor=indoor)
    return rag_service.list_pois(filters=filters, limit=limit)


@router.post("/search", response_model=RagSearchResponse)
def search_pois(request: RagSearchRequest) -> RagSearchResponse:
    items = rag_service.search(query=request.query, top_k=request.top_k, filters=request.filters)
    return RagSearchResponse(count=len(items), total=rag_service.total, items=items)


@router.post("/reload")
def reload_rag_data() -> dict:
    total = rag_service.reload()
    return {"status": "ok", "total": total}
