from __future__ import annotations

import json
import re
from typing import Any

import httpx

from backend.core.config import get_settings


class LLMService:
    """MiniMax text client used by the travel assistant."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_minimax_configured(self) -> bool:
        return bool(self.settings.minimax_api_key)

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_completion_tokens: int = 700,
    ) -> dict[str, Any]:
        if not self.is_minimax_configured:
            raise RuntimeError("Minimax API key is not configured.")

        payload = {
            "model": self.settings.minimax_model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": max_completion_tokens,
        }

        with httpx.Client(timeout=self.settings.minimax_timeout_seconds) as client:
            response = client.post(
                self._chat_url(),
                headers={
                    "Authorization": f"Bearer {self.settings.minimax_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        base_resp = data.get("base_resp") or {}
        if base_resp.get("status_code") not in (None, 0):
            message = base_resp.get("status_msg") or "Minimax returned an error."
            raise RuntimeError(message)

        content = self._extract_content(data)
        return {
            "content": self._strip_reasoning(content),
            "raw_content": content,
            "model": data.get("model") or self.settings.minimax_model,
            "usage": data.get("usage") or {},
            "id": data.get("id"),
            "sensitive": {
                "input": data.get("input_sensitive"),
                "output": data.get("output_sensitive"),
            },
        }

    def parse_itinerary_text(self, itinerary_text: str) -> dict | None:
        if not self.is_minimax_configured:
            return None

        result = self.chat(
            [
                {
                    "role": "system",
                    "content": "你是旅行行程解析器。只返回严格 JSON，不要输出解释。",
                },
                {
                    "role": "user",
                    "content": f"把下面的旅行行程解析成 JSON，字段包含 destination、days、notes：\n{itinerary_text}",
                },
            ],
            temperature=0.2,
            max_completion_tokens=900,
        )
        try:
            return json.loads(result["content"])
        except json.JSONDecodeError:
            return {"raw": result["content"]}

    def _chat_url(self) -> str:
        base = self.settings.minimax_api_base.rstrip("/")
        if base.endswith("/chat/completions") or base.endswith("/text/chatcompletion_v2"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    def _extract_content(self, data: dict[str, Any]) -> str:
        choices = data.get("choices") or []
        if not choices:
            return ""

        message = choices[0].get("message") or {}
        content = message.get("content") or ""
        if isinstance(content, list):
            return "\n".join(str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content)
        return str(content)

    def _strip_reasoning(self, content: str) -> str:
        cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL | re.IGNORECASE)
        return cleaned.strip()
