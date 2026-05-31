from __future__ import annotations

from fastapi import APIRouter

from backend.models.travel import AssistantChatRequest, AssistantChatResponse
from backend.services.agent_service import AgentService


router = APIRouter(prefix="/api/agent", tags=["agent"])
agent_service = AgentService()


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(request: AssistantChatRequest) -> AssistantChatResponse:
    return agent_service.chat(request)
