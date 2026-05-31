from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import get_settings
from backend.routes import agent, health, images, rag, travel


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI Travel Planner backend API with local RAG planning and placeholder multimodal providers.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(rag.router)
app.include_router(travel.router)
app.include_router(images.router)
app.include_router(agent.router)


@app.get("/")
def root() -> dict:
    return {
        "message": "AI Travel Planner API",
        "docs": "/docs",
        "health": "/health",
    }
