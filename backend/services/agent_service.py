from __future__ import annotations

import json
import re
from typing import Any

from backend.models.travel import AssistantChatRequest, AssistantChatResponse, ItineraryDay, ItineraryResponse
from backend.services.llm_service import LLMService
from backend.services.weather_service import WeatherService
from backend.utils.text import contains_any, normalize_text


SLOT_LABELS = {"morning", "lunch", "afternoon", "evening", "night"}


class AgentService:
    """Travel assistant facade for local rules and MiniMax chat."""

    def __init__(self) -> None:
        self.llm_service = LLMService()
        self.weather_service = WeatherService()

    def get_weather(self, city: str, days: int = 1) -> dict:
        return self.weather_service.get_weather(city, days=days)

    def polish_itinerary(
        self,
        destination: str,
        days: list[ItineraryDay],
        request_context: dict[str, Any],
        budget_strategy: dict | None = None,
        weather: dict | None = None,
    ) -> dict:
        fallback = self._fallback_itinerary_polish(destination, days, request_context, budget_strategy)
        if not self.llm_service.is_minimax_configured:
            return {
                "provider": "local_fallback",
                "configured": False,
                **fallback,
                "error": "minimax_not_configured",
            }

        try:
            result = self.llm_service.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "你是 AI Travel Planner 的资深行程规划师。"
                            "你只能基于用户给定的 RAG POI 和结构化行程做润色、解释和策略建议，不能新增不存在的景点、店名、票价、营业时间或实时信息。"
                            "必须只返回严格 JSON，不要 Markdown，不要解释。"
                            "JSON 格式："
                            "{\"headline\":\"...\",\"trip_note\":\"...\","
                            "\"day_notes\":[{\"day\":1,\"title\":\"...\",\"strategy\":\"...\"}],"
                            "\"slot_reasons\":[{\"day\":1,\"slot_index\":0,\"text\":\"...\"}]}"
                            "headline 控制在 28 个中文字符内，适合做页面主标题。"
                            "trip_note 控制在 90 个中文字符内，说明这条路线为什么适合用户。"
                            "每个 day_notes.title 控制在 34 个中文字符内，保留 Day 编号；strategy 控制在 70 个中文字符内。"
                            "每个 slot_reasons.text 控制在 45 个中文字符内，只说明该地点匹配用户需求、天气、预算或动线的原因。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "destination": destination,
                                "request": request_context,
                                "budget_strategy": budget_strategy,
                                "weather": weather,
                                "days": [
                                    {
                                        "day": day.day,
                                        "title": day.title,
                                        "focus_districts": day.focus_districts,
                                        "weather": day.weather,
                                        "total_duration_minutes": day.total_duration_minutes,
                                        "slots": [
                                            {
                                                "index": index,
                                                "label": slot.label,
                                                "name": slot.poi.name if slot.poi else slot.title,
                                                "district": slot.poi.district if slot.poi else None,
                                                "type": slot.poi.type if slot.poi else None,
                                                "category": slot.poi.category if slot.poi else None,
                                                "description": slot.poi.description if slot.poi else slot.description,
                                                "tags": slot.poi.tags if slot.poi else [],
                                                "budget_level": slot.poi.budget_level if slot.poi else None,
                                                "indoor": slot.poi.indoor if slot.poi else None,
                                            }
                                            for index, slot in enumerate(day.slots)
                                        ],
                                    }
                                    for day in days
                                ],
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
                temperature=0.45,
                max_completion_tokens=2600,
            )
            parsed = self._parse_itinerary_polish(result["content"], days)
            merged = self._merge_itinerary_polish(fallback, parsed)
            return {
                "provider": "minimax",
                "configured": True,
                "model": result.get("model"),
                **merged,
                "usage": result.get("usage", {}),
            }
        except Exception as exc:
            return {
                "provider": "local_fallback",
                "configured": True,
                **fallback,
                "error": str(exc),
            }

    def build_poi_guides(self, destination: str, days: list[ItineraryDay]) -> dict:
        fallback = self._fallback_poi_guides(days)
        if not self.llm_service.is_minimax_configured:
            return {
                "provider": "local_fallback",
                "configured": False,
                "guides": fallback,
                "error": "minimax_not_configured",
            }

        try:
            result = self.llm_service.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "你是旅行景点攻略助手。根据结构化 POI，为每个景点生成简短实用攻略。"
                            "必须只返回 JSON，不要 Markdown，不要解释。"
                            "JSON 格式：{\"guides\":[{\"day\":1,\"slot_index\":0,\"text\":\"...\"}]}。"
                            "slot_index 是当天 slots 的 0 基索引。"
                            "每个 text 控制在 45 到 75 个中文字符，最多 2 句。"
                            "内容要具体但不要冗长，优先写游玩重点、拍照/用餐/避雨/动线小建议。"
                            "不要编造票价、营业时间、具体时刻、仪式活动、具体店名、实时排队或不存在的设施。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "destination": destination,
                                "days": [
                                    {
                                        "day": day.day,
                                        "weather": day.weather,
                                        "slots": [
                                            {
                                                "index": index,
                                                "name": slot.poi.name if slot.poi else slot.title,
                                                "district": slot.poi.district if slot.poi else None,
                                                "type": slot.poi.type if slot.poi else None,
                                                "category": slot.poi.category if slot.poi else None,
                                                "description": slot.poi.description if slot.poi else slot.description,
                                                "tags": slot.poi.tags if slot.poi else [],
                                                "indoor": slot.poi.indoor if slot.poi else None,
                                                "recommended_time": slot.poi.recommended_time if slot.poi else [],
                                            }
                                            for index, slot in enumerate(day.slots)
                                        ],
                                    }
                                    for day in days
                                ],
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
                temperature=0.35,
                max_completion_tokens=4200,
            )
            guides = self._parse_poi_guides(result["content"])
            return {
                "provider": "minimax",
                "configured": True,
                "model": result.get("model"),
                "guides": {**fallback, **guides},
                "usage": result.get("usage", {}),
            }
        except Exception as exc:
            return {
                "provider": "local_fallback",
                "configured": True,
                "guides": fallback,
                "error": str(exc),
            }

    def build_adjustment_operations(
        self,
        feedback: str,
        itinerary: ItineraryResponse,
        active_day: int | None = None,
    ) -> dict:
        fallback = self._fallback_adjustment_operations(feedback, itinerary, active_day)
        if not self.llm_service.is_minimax_configured:
            return {
                "provider": "local_fallback",
                "configured": False,
                "operations": fallback,
                "error": "minimax_not_configured",
            }

        try:
            result = self.llm_service.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "你是旅行行程编辑器。把用户的自然语言调整需求解析成 JSON 操作。"
                            "只返回 JSON，不要 Markdown，不要解释。"
                            "JSON 格式：{\"operations\":[{\"type\":\"move_slot\",\"poi_name\":\"建大美食街\","
                            "\"source_day\":1,\"target_day\":2,\"target_label\":\"evening\"}]}。"
                            "只允许 type=move_slot。target_label 只能是 morning/lunch/afternoon/evening/night/null。"
                            "今天等于 active_day；明天等于 active_day+1；后天等于 active_day+2。"
                            "poi_name 必须来自 itinerary 中已有的 poi 名称。无法确定时返回空 operations。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "active_day": active_day,
                                "feedback": feedback,
                                "itinerary": self._operation_context(itinerary),
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
                temperature=0.1,
                max_completion_tokens=1000,
            )
            operations = self._parse_adjustment_operations(result["content"])
            return {
                "provider": "minimax",
                "configured": True,
                "model": result.get("model"),
                "operations": operations or fallback,
                "usage": result.get("usage", {}),
            }
        except Exception as exc:
            return {
                "provider": "local_fallback",
                "configured": True,
                "operations": fallback,
                "error": str(exc),
            }

    def build_transition_hints(self, destination: str, days: list[ItineraryDay]) -> dict:
        fallback = self._fallback_transition_hints(days)
        if not self.llm_service.is_minimax_configured:
            return {
                "provider": "local_fallback",
                "configured": False,
                "hints": fallback,
                "error": "minimax_not_configured",
            }

        try:
            result = self.llm_service.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "你是旅行路线衔接助手。根据结构化行程，为每个景点到下一站生成交通建议。"
                            "必须只返回 JSON，不要 Markdown，不要解释。"
                            "JSON 格式：{\"hints\":[{\"day\":1,\"from_index\":0,\"text\":\"...\"}]}。"
                            "from_index 是当天 slots 的 0 基索引。"
                            "只给有下一站的 slot 生成建议，最后一站不要生成。"
                            "每条 text 需要给出具体前往方式，格式类似："
                            "可乐市场（松坡区）到解放村（龙山区）建议乘地铁：\n"
                            "- 步行至**综合运动场站**，乘**9号线**到**国会议事堂站**，再换乘**6号线**到**解放村站**。\n"
                            "- 出站后步行或短程打车到目的地。"
                            "text 必须包含换行符，第一行写“起点到终点建议乘地铁/公交/步行/打车：”，后续用 - 写步骤。"
                            "如果地铁不合适，建议公交；如果距离较近，建议步行；如果跨区复杂或夜间，建议打车。"
                            "可以写常见线路和站名，但不要写运行方向、票价或精确分钟数。"
                            "如果你不确定具体地铁站名，就改用公交、打车或步行建议，不要硬编。"
                            "每条 text 控制在 120 个中文字符以内。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "destination": destination,
                                "days": [
                                    {
                                        "day": day.day,
                                        "weather": day.weather,
                                        "slots": [
                                            {
                                                "index": index,
                                                "name": slot.poi.name if slot.poi else slot.title,
                                                "district": slot.poi.district if slot.poi else None,
                                                "lat": slot.poi.lat if slot.poi else None,
                                                "lng": slot.poi.lng if slot.poi else None,
                                                "category": slot.poi.category if slot.poi else None,
                                            }
                                            for index, slot in enumerate(day.slots)
                                        ],
                                    }
                                    for day in days
                                ],
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
                temperature=0.2,
                max_completion_tokens=3200,
            )
            hints = self._parse_transition_hints(result["content"])
            return {
                "provider": "minimax",
                "configured": True,
                "model": result.get("model"),
                "hints": {**fallback, **hints},
                "usage": result.get("usage", {}),
            }
        except Exception as exc:
            return {
                "provider": "local_fallback",
                "configured": True,
                "hints": fallback,
                "error": str(exc),
            }

    def feedback_hints(self, feedback: str) -> dict:
        text = normalize_text(feedback)
        return {
            "prefer_indoor": contains_any(text, ["雨", "下雨", "室内", "避雨", "太热", "太冷"]),
            "reduce_intensity": contains_any(text, ["太累", "轻松", "少一点", "不想赶", "慢一点"]),
            "lower_budget": contains_any(text, ["便宜", "省钱", "预算低", "低预算"]),
        }

    def chat(self, request: AssistantChatRequest) -> AssistantChatResponse:
        if not self.llm_service.is_minimax_configured:
            return AssistantChatResponse(
                reply=self._local_reply(request.message),
                provider="local_fallback",
                configured=False,
                metadata={"reason": "minimax_not_configured"},
            )

        messages = self._build_minimax_messages(request)
        try:
            result = self.llm_service.chat(messages)
        except Exception as exc:
            return AssistantChatResponse(
                reply=self._local_reply(request.message),
                provider="local_fallback",
                model=self.llm_service.settings.minimax_model,
                configured=True,
                metadata={"reason": "minimax_request_failed", "error": str(exc)},
            )

        return AssistantChatResponse(
            reply=result["content"] or self._local_reply(request.message),
            provider="minimax",
            model=result["model"],
            configured=True,
            metadata={
                "request_id": result.get("id"),
                "usage": result.get("usage", {}),
                "sensitive": result.get("sensitive", {}),
            },
        )

    def _build_minimax_messages(self, request: AssistantChatRequest) -> list[dict[str, str]]:
        messages = [
            {
                "role": "system",
                "content": (
                    "你是 AI Travel Planner 的旅行助手，使用中文回答。"
                    "你要结合当前行程，为用户处理旅途中遇到的问题，例如下雨、太累、换餐厅、"
                    "找附近景点、预算控制、路线顺序和单日安排。"
                    "默认回答必须简短，控制在 2 到 4 句，或最多 3 条要点。"
                    "不要使用表格，不要写长标题，不要反复解释背景。"
                    "优先给直接建议：去哪、怎么调、为什么。"
                    "只有用户明确要求“详细、展开、列清单、做表格”时，才输出更长内容。"
                    "不要编造当前行程或 RAG 数据里没有的具体餐厅、店名、营业时间、票价或实时交通。"
                    "如果缺少具体餐厅数据，就推荐区域类型，例如“塔下餐饮区、附近韩餐馆、咖啡馆”，不要虚构店名。"
                    "如果问题需要真实天气或地图数据，但当前上下文没有提供，请说明需要接入对应 API 后确认。"
                ),
            },
            {
                "role": "user",
                "content": "当前结构化行程如下：\n" + self._itinerary_context(request.itinerary),
            },
        ]

        for item in request.history[-6:]:
            content = (item.content or item.text or "").strip()
            if not content:
                continue
            role = "assistant" if item.role in {"ai", "assistant"} else "user"
            messages.append({"role": role, "content": content})

        messages.append({"role": "user", "content": request.message})
        return messages

    def _itinerary_context(self, itinerary: ItineraryResponse) -> str:
        data: dict[str, Any] = {
            "destination": itinerary.destination,
            "summary": itinerary.summary,
            "warnings": itinerary.warnings,
            "metadata": {
                "pace": itinerary.metadata.get("pace"),
                "budget_level": itinerary.metadata.get("budget_level"),
                "rag_dataset_city": itinerary.metadata.get("rag_dataset_city"),
                "weather": itinerary.metadata.get("weather"),
            },
            "days": [],
        }
        for day in itinerary.days:
            data["days"].append(
                {
                    "day": day.day,
                    "title": day.title,
                    "focus_districts": day.focus_districts,
                    "total_duration_minutes": day.total_duration_minutes,
                    "weather": day.weather,
                    "slots": [
                        {
                            "label": slot.label,
                            "title": slot.title,
                            "poi": slot.poi.name if slot.poi else None,
                            "district": slot.poi.district if slot.poi else None,
                            "category": slot.poi.category if slot.poi else None,
                            "indoor": slot.poi.indoor if slot.poi else None,
                            "budget_level": slot.poi.budget_level if slot.poi else None,
                            "duration_minutes": slot.duration_minutes,
                        }
                        for slot in day.slots
                    ],
                }
            )
        return json.dumps(data, ensure_ascii=False)

    def _operation_context(self, itinerary: ItineraryResponse) -> dict:
        return {
            "destination": itinerary.destination,
            "days": [
                {
                    "day": day.day,
                    "slots": [
                        {
                            "index": index,
                            "label": slot.label,
                            "title": slot.title,
                            "poi_name": slot.poi.name if slot.poi else None,
                            "district": slot.poi.district if slot.poi else None,
                        }
                        for index, slot in enumerate(day.slots)
                    ],
                }
                for day in itinerary.days
            ],
        }

    def _parse_itinerary_polish(self, content: str, days: list[ItineraryDay]) -> dict[str, Any]:
        parsed = self._json_object_from_content(content)
        day_numbers = {day.day for day in days}
        slot_limits = {day.day: len(day.slots) for day in days}

        day_notes: list[dict[str, Any]] = []
        for item in parsed.get("day_notes", []):
            raw_day = item.get("day")
            day = int(raw_day) if str(raw_day).isdigit() else raw_day
            if day not in day_numbers:
                continue
            title = self._clean_short_text(item.get("title", ""), 42)
            strategy = self._clean_short_text(item.get("strategy", ""), 90)
            if title or strategy:
                day_notes.append({"day": day, "title": title, "strategy": strategy})

        slot_reasons: list[dict[str, Any]] = []
        for item in parsed.get("slot_reasons", []):
            raw_day = item.get("day")
            raw_index = item.get("slot_index")
            day = int(raw_day) if str(raw_day).isdigit() else raw_day
            index = int(raw_index) if str(raw_index).isdigit() else raw_index
            if day not in slot_limits or not isinstance(index, int) or index < 0 or index >= slot_limits[day]:
                continue
            text = self._clean_short_text(item.get("text", ""), 58)
            if text:
                slot_reasons.append({"day": day, "slot_index": index, "text": text})

        return {
            "headline": self._clean_short_text(parsed.get("headline", ""), 36),
            "trip_note": self._clean_short_text(parsed.get("trip_note", ""), 110),
            "day_notes": day_notes,
            "slot_reasons": slot_reasons,
        }

    def _merge_itinerary_polish(self, fallback: dict[str, Any], parsed: dict[str, Any]) -> dict[str, Any]:
        merged = {
            "headline": parsed.get("headline") or fallback.get("headline", ""),
            "trip_note": parsed.get("trip_note") or fallback.get("trip_note", ""),
            "day_notes": fallback.get("day_notes", []),
            "slot_reasons": fallback.get("slot_reasons", []),
        }

        day_notes = {item["day"]: dict(item) for item in merged["day_notes"] if "day" in item}
        for item in parsed.get("day_notes", []):
            current = day_notes.get(item["day"], {"day": item["day"]})
            if item.get("title"):
                current["title"] = item["title"]
            if item.get("strategy"):
                current["strategy"] = item["strategy"]
            day_notes[item["day"]] = current
        merged["day_notes"] = list(day_notes.values())

        slot_reasons = {
            (item["day"], item["slot_index"]): dict(item)
            for item in merged["slot_reasons"]
            if "day" in item and "slot_index" in item
        }
        for item in parsed.get("slot_reasons", []):
            slot_reasons[(item["day"], item["slot_index"])] = item
        merged["slot_reasons"] = list(slot_reasons.values())
        return merged

    def _json_object_from_content(self, content: str) -> dict[str, Any]:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            text = text.removeprefix("json").strip()
        if "{" in text and "}" in text:
            text = text[text.find("{") : text.rfind("}") + 1]
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}

    def _clean_short_text(self, value: Any, max_length: int) -> str:
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        text = text.strip("`#-* ")
        if len(text) > max_length:
            text = text[:max_length].rstrip("，、；; ") + "。"
        return text

    def _parse_adjustment_operations(self, content: str) -> list[dict[str, Any]]:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            text = text.removeprefix("json").strip()
        if "{" in text and "}" in text:
            text = text[text.find("{") : text.rfind("}") + 1]
        parsed = json.loads(text)
        operations = []
        for item in parsed.get("operations", []):
            if item.get("type") != "move_slot":
                continue
            poi_name = str(item.get("poi_name") or "").strip()
            target_day = item.get("target_day")
            if not poi_name or not isinstance(target_day, int):
                continue
            operations.append(
                {
                    "type": "move_slot",
                    "poi_name": poi_name,
                    "source_day": item.get("source_day") if isinstance(item.get("source_day"), int) else None,
                    "target_day": target_day,
                    "target_label": item.get("target_label") if item.get("target_label") in SLOT_LABELS else None,
                }
            )
        return operations

    def _fallback_adjustment_operations(
        self,
        feedback: str,
        itinerary: ItineraryResponse,
        active_day: int | None,
    ) -> list[dict[str, Any]]:
        text = normalize_text(feedback)
        poi_names = [
            slot.poi.name
            for day in itinerary.days
            for slot in day.slots
            if slot.poi and slot.poi.name and normalize_text(slot.poi.name) in text
        ]
        if not poi_names:
            return []

        target_day = self._extract_target_day(text, active_day)
        if not target_day:
            return []

        return [
            {
                "type": "move_slot",
                "poi_name": poi_names[0],
                "source_day": self._extract_source_day(text, active_day),
                "target_day": target_day,
                "target_label": self._extract_target_label(text),
            }
        ]

    def _extract_source_day(self, text: str, active_day: int | None) -> int | None:
        if active_day and "今天" in text:
            return active_day
        match = re.search(r"(?:day|第)\s*(\d+)\s*(?:天|日)?", text, flags=re.IGNORECASE)
        return int(match.group(1)) if match else None

    def _extract_target_day(self, text: str, active_day: int | None) -> int | None:
        if active_day and "后天" in text:
            return active_day + 2
        if active_day and "明天" in text:
            return active_day + 1
        patterns = [
            r"(?:移到|安排到|放到|调整到|加到|加入|挪到)\s*(?:day|第)\s*(\d+)\s*(?:天|日)?",
            r"(?:day|第)\s*(\d+)\s*(?:天|日)?.{0,8}(?:行程|路线)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return int(match.group(1))
        return None

    def _extract_target_label(self, text: str) -> str | None:
        if contains_any(text, ["上午", "早上", "早晨"]):
            return "morning"
        if contains_any(text, ["中午", "午餐", "午饭"]):
            return "lunch"
        if "下午" in text:
            return "afternoon"
        if contains_any(text, ["晚上", "傍晚", "晚餐", "夜景"]):
            return "evening"
        if contains_any(text, ["夜间", "深夜"]):
            return "night"
        return None

    def _parse_transition_hints(self, content: str) -> dict[str, str]:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            text = text.removeprefix("json").strip()
        if "{" in text and "}" in text:
            text = text[text.find("{") : text.rfind("}") + 1]
        parsed = json.loads(text)
        hints: dict[str, str] = {}
        for item in parsed.get("hints", []):
            day = item.get("day")
            index = item.get("from_index")
            hint = str(item.get("text", "")).strip()
            if day is None or index is None or not hint:
                continue
            hints[f"{day}:{index}"] = hint
        return hints

    def _parse_poi_guides(self, content: str) -> dict[str, str]:
        text = content.strip()
        if text.startswith("```"):
            text = text.strip("`")
            text = text.removeprefix("json").strip()
        if "{" in text and "}" in text:
            text = text[text.find("{") : text.rfind("}") + 1]
        parsed = json.loads(text)
        guides: dict[str, str] = {}
        for item in parsed.get("guides", []):
            day = item.get("day")
            index = item.get("slot_index")
            guide = str(item.get("text", "")).strip()
            if day is None or index is None or not guide:
                continue
            guides[f"{day}:{index}"] = self._clean_poi_guide(guide)
        return guides

    def _clean_poi_guide(self, guide: str) -> str:
        text = re.sub(r"\s+", " ", guide).strip()
        text = re.sub(r"(?:约|大约)?\d{1,2}[:：]\d{2}", "合适时段", text)
        text = re.sub(r"(?:约|大约)?\d{1,2}点(?:半)?", "合适时段", text)
        parts = [part for part in re.split(r"(?<=[。！？!?])", text) if part.strip()]
        if parts:
            text = "".join(parts[:2]).strip()
        if len(text) > 95:
            text = text[:95].rstrip("，、；; ") + "。"
        return text

    def _fallback_itinerary_polish(
        self,
        destination: str,
        days: list[ItineraryDay],
        request_context: dict[str, Any],
        budget_strategy: dict | None,
    ) -> dict[str, Any]:
        budget_label = (budget_strategy or {}).get("label") or request_context.get("budget_level") or "中等"
        pace = request_context.get("pace") or "balanced"
        interests = request_context.get("interests") or []
        interest_text = "、".join(interests[:3]) if isinstance(interests, list) else str(interests or "")
        headline = f"{destination}{len(days)}日智能路线"
        trip_note = f"已按{budget_label}预算、{pace}节奏和{interest_text or '当前偏好'}组织路线，优先保持区域顺路。"

        day_notes: list[dict[str, Any]] = []
        slot_reasons: list[dict[str, Any]] = []
        for day in days:
            districts = "、".join(day.focus_districts[:2]) if day.focus_districts else destination
            day_notes.append(
                {
                    "day": day.day,
                    "title": day.title,
                    "strategy": f"当天集中在{districts}，减少跨区移动，按体力可压缩停留时间。",
                }
            )
            for index, slot in enumerate(day.slots):
                poi = slot.poi
                if not poi:
                    continue
                tags = "、".join(poi.tags[:2]) or poi.category
                slot_reasons.append(
                    {
                        "day": day.day,
                        "slot_index": index,
                        "text": f"匹配{tags}偏好，并与当天区域动线较顺。",
                    }
                )

        return {
            "headline": headline,
            "trip_note": trip_note,
            "day_notes": day_notes,
            "slot_reasons": slot_reasons,
        }

    def _fallback_poi_guides(self, days: list[ItineraryDay]) -> dict[str, str]:
        guides: dict[str, str] = {}
        for day in days:
            for index, slot in enumerate(day.slots):
                poi = slot.poi
                if not poi:
                    guides[f"{day.day}:{index}"] = "建议按当天体力灵活停留，先确认交通位置，再决定是否延长游玩。"
                    continue
                tag_text = "、".join(poi.tags[:3])
                if poi.type == "restaurant":
                    text = f"适合安排用餐和短暂休息，优先尝试{tag_text or poi.category}相关体验，避开正餐高峰更从容。"
                elif poi.type == "cafe":
                    text = "适合放慢节奏休息和拍照，建议预留一点排队时间，顺路逛周边小店。"
                elif poi.type == "shopping":
                    text = "适合边走边逛，先锁定想买的品类；如果下雨，可把这里作为灵活停留点。"
                elif poi.type == "nightlife":
                    text = "更适合傍晚后前往，注意返程交通时间，同行游玩会更稳妥。"
                else:
                    text = f"建议先看核心景观点再慢慢拍照，重点关注{tag_text or poi.category}，预留缓冲时间。"
                guides[f"{day.day}:{index}"] = text
        return guides

    def _fallback_transition_hints(self, days: list[ItineraryDay]) -> dict[str, str]:
        hints: dict[str, str] = {}
        for day in days:
            for index, slot in enumerate(day.slots[:-1]):
                next_slot = day.slots[index + 1]
                current_poi = slot.poi
                next_poi = next_slot.poi
                if current_poi and next_poi and current_poi.district == next_poi.district:
                    text = (
                        f"{current_poi.name}（{current_poi.district}）到{next_poi.name}（{next_poi.district}）"
                        "距离较近：\n- 建议步行或短程打车，按地图导航直达。"
                    )
                elif next_poi:
                    text = (
                        f"{current_poi.name if current_poi else '当前景点'}"
                        f"到{next_poi.name}（{next_poi.district}）建议乘地铁：\n"
                        "- 先前往附近地铁站，按地图选择最少换乘路线；夜间或行李多可打车。"
                    )
                else:
                    text = "下一站建议乘地铁：\n- 先前往附近地铁站，按地图选择最少换乘路线。"
                hints[f"{day.day}:{index}"] = text
        return hints

    def _local_reply(self, message: str) -> str:
        hints = self.feedback_hints(message)
        if hints["prefer_indoor"]:
            return "我建议优先把室外景点替换为室内景点、商场、博物馆或咖啡馆，并把夜景类安排保留为天气好转后的备选。"
        if hints["reduce_intensity"]:
            return "我建议减少夜间或远距离移动，单日保留 2 到 3 个核心地点，中间加入咖啡馆休息。"
        if hints["lower_budget"]:
            return "我建议优先选择低预算 POI、传统市场小吃和公共交通路线，减少高消费商圈停留。"
        return "我已收到你的问题。Minimax 可用后，我会结合当前行程给出更具体的旅行建议。"
