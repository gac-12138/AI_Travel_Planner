from __future__ import annotations

from fastapi import APIRouter

from backend.models.travel import (
    ImageGenerationRequest,
    ImageGenerationResponse,
    ImagePromptRequest,
    ImagePromptResponse,
)
from backend.services.image_service import ImageService


router = APIRouter(prefix="/api/images", tags=["images"])
image_service = ImageService()


@router.post("/prompt", response_model=ImagePromptResponse)
def build_image_prompt(request: ImagePromptRequest) -> ImagePromptResponse:
    return image_service.build_prompt(request)


@router.post("/generate", response_model=ImageGenerationResponse)
def generate_image(request: ImageGenerationRequest) -> ImageGenerationResponse:
    return image_service.generate_image(request)
