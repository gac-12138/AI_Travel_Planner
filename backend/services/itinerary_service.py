from __future__ import annotations

from collections import Counter

from backend.models.travel import (
    AdjustItineraryRequest,
    ItineraryDay,
    ItineraryResponse,
    ItinerarySlot,
    POI,
    RagFilters,
    TravelPlanRequest,
)
from backend.services.agent_service import AgentService
from backend.services.rag_service import RAGService


SLOT_LABELS = {
    "morning": "上午",
    "lunch": "午餐",
    "afternoon": "下午",
    "evening": "晚上",
    "night": "夜间",
}

PACE_SLOTS = {
    "relaxed": ["morning", "afternoon", "evening"],
    "balanced": ["morning", "lunch", "afternoon", "evening"],
    "intensive": ["morning", "lunch", "afternoon", "evening", "night"],
}

SLOT_TYPE_PRIORITY = {
    "morning": ["attraction", "cafe"],
    "lunch": ["restaurant"],
    "afternoon": ["attraction", "shopping", "cafe"],
    "evening": ["restaurant", "attraction", "shopping"],
    "night": ["nightlife", "attraction", "shopping", "cafe"],
}

DISTRICT_CLUSTERS = [
    ["钟路区", "中区"],
    ["龙山区", "麻浦区", "西大门区"],
    ["江南区", "瑞草区", "松坡区"],
    ["永登浦区", "广津区", "城东区"],
]

RAG_DATASET_CITIES = ("首尔", "釜山")
DEFAULT_RAG_DATASET_CITY = "首尔"
RAG_DATASET_CITY_TEXT = "首尔/釜山"
RAG_DATASET_PREFIX = {
    "首尔": "seoul_",
    "釜山": "busan_",
}
RAG_DATASET_ALIASES = {
    "首尔": ("首尔", "seoul", "서울"),
    "釜山": ("釜山", "busan", "부산"),
}

BUDGET_LABELS = {
    "low": "经济",
    "medium": "中等",
    "high": "豪华",
}

BUDGET_SCORE_MAP = {
    "low": {"low": 10, "medium": 1, "high": -14},
    "medium": {"low": 3, "medium": 8, "high": 1},
    "high": {"low": 1, "medium": 4, "high": 10},
}


class ItineraryService:
    def __init__(self, rag_service: RAGService | None = None) -> None:
        self.rag_service = rag_service or RAGService()
        self.agent_service = AgentService()

    def create_plan(self, request: TravelPlanRequest) -> ItineraryResponse:
        destination = request.destination.strip() or DEFAULT_RAG_DATASET_CITY
        dataset_city = self._dataset_city_for_destination(destination)
        dataset_text = dataset_city or RAG_DATASET_CITY_TEXT
        query = self._build_query(request)
        filters = RagFilters(budget_level=request.budget_level) if request.budget_level else RagFilters()
        search_items = self.rag_service.search(
            query=query,
            top_k=200,
            filters=filters,
            exclude_ids=set(request.avoid_ids),
        )
        search_items = self._filter_search_items_by_city(search_items, dataset_city)

        if len(search_items) < request.days * 3 and request.budget_level:
            search_items = self.rag_service.search(query=query, top_k=200, exclude_ids=set(request.avoid_ids))
            search_items = self._filter_search_items_by_city(search_items, dataset_city)

        poi_scores = {item.poi.id: item.score for item in search_items}
        candidate_pois = [item.poi for item in search_items]
        if not candidate_pois:
            candidate_pois = self._filter_pois_by_city(
                self.rag_service.list_pois(limit=200),
                dataset_city,
            )[:50]
            poi_scores = {poi.id: 1.0 for poi in candidate_pois}

        focus_districts = self._choose_focus_districts(candidate_pois, request.days)
        used_ids: set[str] = set(request.avoid_ids)
        days: list[ItineraryDay] = []
        warnings: list[str] = []
        pace = request.pace if request.pace in PACE_SLOTS else "balanced"
        weather = self.agent_service.get_weather(destination, request.days)
        daily_weather = weather.get("daily", [])

        for day_number in range(1, request.days + 1):
            day_focus = focus_districts[day_number - 1] if day_number - 1 < len(focus_districts) else []
            slots: list[ItinerarySlot] = []
            day_weather = self._weather_for_day(daily_weather, day_number)

            for slot_name in PACE_SLOTS[pace]:
                poi = self._select_poi_for_slot(
                    slot_name=slot_name,
                    candidates=candidate_pois,
                    poi_scores=poi_scores,
                    used_ids=used_ids,
                    focus_districts=day_focus,
                    budget_level=request.budget_level,
                )
                if not poi:
                    continue

                used_ids.add(poi.id)
                slots.append(self._build_slot(slot_name, poi))

            if not slots:
                warnings.append(f"Day {day_number} 未找到足够匹配的 RAG 数据，已跳过。")
                continue

            days.append(
                ItineraryDay(
                    day=day_number,
                    title=self._day_title(day_number, day_focus, slots, destination),
                    focus_districts=day_focus,
                    weather=day_weather,
                    slots=slots,
                    total_duration_minutes=sum(slot.duration_minutes for slot in slots),
                )
            )

        if dataset_city is None:
            warnings.append(
                f"当前只接入{RAG_DATASET_CITY_TEXT} RAG 演示数据，已保留用户目的地“{destination}”，"
                f"但推荐 POI 仍来自{RAG_DATASET_CITY_TEXT}样例库。"
            )

        budget_strategy = self._budget_strategy(request.budget_level, days)
        polish_result = self._apply_itinerary_polish(
            destination,
            days,
            {
                "mode": "create",
                "days": request.days,
                "budget_level": request.budget_level,
                "interests": request.interests,
                "travel_style": request.travel_style,
                "pace": pace,
                "notes": request.notes,
            },
            budget_strategy,
            weather,
        )
        guide_result = self._apply_poi_guides(destination, days)
        transition_result = self._apply_transition_hints(destination, days)
        summary = polish_result.get("trip_note") or f"已基于 {len(candidate_pois)} 条{dataset_text} RAG 演示数据，为“{destination}”生成 {len(days)} 天游玩计划。"
        return ItineraryResponse(
            destination=destination,
            days=days,
            summary=summary,
            matched_pois=candidate_pois[:12],
            warnings=warnings,
            metadata={
                "pace": pace,
                "budget_level": request.budget_level,
                "query": query,
                "requested_destination": destination,
                "rag_dataset_city": dataset_text,
                "rag_dataset_cities": list(RAG_DATASET_CITIES),
                "selected_rag_dataset_city": dataset_city,
                "budget_strategy": budget_strategy,
                "ai_polish": polish_result,
                "weather": weather,
                "poi_guides": guide_result,
                "transition_hints": transition_result,
            },
        )

    def adjust_plan(self, request: AdjustItineraryRequest) -> ItineraryResponse:
        hints = self.agent_service.feedback_hints(request.feedback)
        dataset_city = self._dataset_city_for_destination(request.itinerary.destination)
        target_budget_level = request.budget_level or request.itinerary.metadata.get("budget_level")
        selected_ids = {
            slot.poi.id
            for day in request.itinerary.days
            for slot in day.slots
            if slot.poi is not None
        }

        adjusted_days: list[ItineraryDay] = []
        warnings: list[str] = []

        for day in request.itinerary.days:
            new_slots: list[ItinerarySlot] = []
            for slot in day.slots:
                if hints["reduce_intensity"] and slot.label == "night":
                    continue
                if hints["reduce_intensity"] and len(new_slots) >= 3:
                    continue

                replacement = None
                if slot.poi and hints["prefer_indoor"] and not slot.poi.indoor:
                    replacement = self._find_replacement(slot.label, selected_ids, indoor=True, dataset_city=dataset_city)
                if (
                    slot.poi
                    and slot.poi.budget_level == "high"
                    and (target_budget_level in {"low", "medium"} or hints["lower_budget"])
                ):
                    replacement = replacement or self._find_replacement(
                        slot.label,
                        selected_ids,
                        budget_level=target_budget_level if target_budget_level in {"low", "medium"} else "low",
                        dataset_city=dataset_city,
                    )

                if replacement:
                    selected_ids.add(replacement.id)
                    new_slots.append(self._build_slot(slot.label, replacement, adjusted=True))
                else:
                    new_slots.append(slot)

            if not new_slots:
                warnings.append(f"Day {day.day} 调整后没有可用安排，保留原始日程。")
                new_slots = day.slots

            adjusted_days.append(
                ItineraryDay(
                    day=day.day,
                    title=day.title,
                    focus_districts=day.focus_districts,
                    weather=day.weather,
                    slots=new_slots,
                    total_duration_minutes=sum(slot.duration_minutes for slot in new_slots),
                )
            )

        operation_result = self.agent_service.build_adjustment_operations(
            request.feedback,
            request.itinerary,
            active_day=request.active_day,
        )
        operation_warnings = self._apply_adjustment_operations(adjusted_days, operation_result.get("operations", []))
        warnings.extend(operation_warnings)

        budget_strategy = self._budget_strategy(target_budget_level, adjusted_days)
        polish_result = self._apply_itinerary_polish(
            request.itinerary.destination,
            adjusted_days,
            {
                "mode": "adjust",
                "feedback": request.feedback,
                "budget_level": target_budget_level,
                "pace": request.itinerary.metadata.get("pace"),
            },
            budget_strategy,
            request.itinerary.metadata.get("weather"),
        )
        guide_result = self._apply_poi_guides(request.itinerary.destination, adjusted_days)
        transition_result = self._apply_transition_hints(request.itinerary.destination, adjusted_days)
        warnings.extend(request.itinerary.warnings)
        return ItineraryResponse(
            destination=request.itinerary.destination,
            days=adjusted_days,
            summary=polish_result.get("trip_note") or f"已根据反馈“{request.feedback}”调整行程。",
            matched_pois=request.itinerary.matched_pois,
            warnings=warnings,
            source="local_agent_rules",
            metadata={
                **request.itinerary.metadata,
                "budget_level": target_budget_level,
                "budget_strategy": budget_strategy,
                "ai_polish": polish_result,
                "adjustment_hints": hints,
                "adjustment_operations": operation_result,
                "poi_guides": guide_result,
                "transition_hints": transition_result,
            },
        )

    def _build_query(self, request: TravelPlanRequest) -> str:
        parts = [
            request.destination,
            request.travel_style or "",
            " ".join(request.interests),
            request.budget_level or "",
            request.notes or "",
        ]
        return " ".join(part for part in parts if part)

    def _dataset_city_for_destination(self, destination: str) -> str | None:
        normalized = destination.strip().lower()
        for city, aliases in RAG_DATASET_ALIASES.items():
            if any(alias.lower() in normalized for alias in aliases):
                return city
        return None

    def _filter_search_items_by_city(self, items: list, dataset_city: str | None) -> list:
        if not dataset_city:
            return items
        prefix = RAG_DATASET_PREFIX.get(dataset_city)
        if not prefix:
            return items
        return [item for item in items if item.poi.id.startswith(prefix)]

    def _filter_pois_by_city(self, pois: list[POI], dataset_city: str | None) -> list[POI]:
        if not dataset_city:
            return pois
        prefix = RAG_DATASET_PREFIX.get(dataset_city)
        if not prefix:
            return pois
        return [poi for poi in pois if poi.id.startswith(prefix)]

    def _choose_focus_districts(self, candidates: list[POI], days: int) -> list[list[str]]:
        counts = Counter(poi.district for poi in candidates)
        ranked_districts = [district for district, _ in counts.most_common()]
        focus: list[list[str]] = []

        for district in ranked_districts:
            cluster = self._cluster_for_district(district)
            if cluster not in focus:
                focus.append(cluster)
            if len(focus) >= days:
                return focus

        for cluster in DISTRICT_CLUSTERS:
            if cluster not in focus:
                focus.append(cluster)
            if len(focus) >= days:
                break

        return focus

    def _weather_for_day(self, daily_weather: list[dict], day_number: int) -> str | None:
        for item in daily_weather:
            if item.get("day") == day_number:
                return item.get("weather")
        if daily_weather and day_number <= len(daily_weather):
            return daily_weather[day_number - 1].get("weather")
        return None

    def _apply_itinerary_polish(
        self,
        destination: str,
        days: list[ItineraryDay],
        request_context: dict,
        budget_strategy: dict,
        weather: dict | None,
    ) -> dict:
        result = self.agent_service.polish_itinerary(
            destination=destination,
            days=days,
            request_context=request_context,
            budget_strategy=budget_strategy,
            weather=weather,
        )

        day_map = {day.day: day for day in days}
        for item in result.get("day_notes", []):
            day_number = item.get("day")
            day = day_map.get(day_number)
            title = str(item.get("title") or "").strip()
            if day and title:
                day.title = title

        for item in result.get("slot_reasons", []):
            day_number = item.get("day")
            slot_index = item.get("slot_index")
            text = str(item.get("text") or "").strip()
            day = day_map.get(day_number)
            if day and isinstance(slot_index, int) and 0 <= slot_index < len(day.slots) and text:
                day.slots[slot_index].reason = text

        return result

    def _apply_transition_hints(self, destination: str, days: list[ItineraryDay]) -> dict:
        result = self.agent_service.build_transition_hints(destination, days)
        hints = result.get("hints", {})
        for day in days:
            for index, slot in enumerate(day.slots):
                hint = hints.get(f"{day.day}:{index}")
                if hint:
                    slot.transition_hint = hint
                elif index == len(day.slots) - 1:
                    slot.transition_hint = "今日最后一站，可就近用餐、休息或按原路返程。"
        return {key: value for key, value in result.items() if key != "hints"}

    def _apply_poi_guides(self, destination: str, days: list[ItineraryDay]) -> dict:
        result = self.agent_service.build_poi_guides(destination, days)
        guides = result.get("guides", {})
        for day in days:
            for index, slot in enumerate(day.slots):
                guide = guides.get(f"{day.day}:{index}")
                if guide:
                    slot.guide = guide
        return {key: value for key, value in result.items() if key != "guides"}

    def _slot_time_bucket(self, slot: ItinerarySlot) -> str | None:
        if not slot.poi:
            return slot.label if slot.label in PACE_SLOTS["intensive"] else None

        poi = slot.poi
        text = " ".join(
            [
                poi.name,
                poi.type,
                poi.category,
                poi.description,
                " ".join(poi.tags),
                " ".join(poi.recommended_time),
            ]
        )
        recommended = set(poi.recommended_time)

        if poi.type == "nightlife" or "night" in recommended or any(key in text for key in ("夜生活", "酒吧")):
            return "night"
        if "evening" in recommended and "lunch" not in recommended:
            return "evening"
        if "lunch" in recommended or poi.type == "restaurant" or any(key in text for key in ("美食", "餐", "市场", "小吃")):
            return "lunch"
        if poi.type == "cafe" or "咖啡" in text:
            return "afternoon"
        return slot.label if slot.label in PACE_SLOTS["intensive"] else None

    def _prioritize_time_sensitive_slots(self, slots: list[ItinerarySlot]) -> None:
        if len(slots) <= 2:
            return

        lunch_indices = [index for index, slot in enumerate(slots) if self._slot_time_bucket(slot) == "lunch"]
        if lunch_indices:
            target_index = 1
            lunch_index = min(lunch_indices, key=lambda index: (abs(index - target_index), index))
            if lunch_index != target_index:
                lunch_slot = slots.pop(lunch_index)
                slots.insert(target_index, lunch_slot)

        if len(slots) <= 3:
            return

        daytime_slots = [slot for slot in slots if self._slot_time_bucket(slot) != "night"]
        night_slots = [slot for slot in slots if self._slot_time_bucket(slot) == "night"]
        slots[:] = daytime_slots + night_slots

    def _slot_sequence_for_day(self, slots: list[ItinerarySlot]) -> list[str]:
        slots_count = len(slots)
        if slots_count <= 0:
            return []
        if slots_count == 1:
            bucket = self._slot_time_bucket(slots[0])
            return [bucket if bucket in PACE_SLOTS["intensive"] else "morning"]

        has_lunch = any(self._slot_time_bucket(slot) == "lunch" for slot in slots)
        if slots_count == 2 and has_lunch:
            lunch_index = next(index for index, slot in enumerate(slots) if self._slot_time_bucket(slot) == "lunch")
            return ["lunch", "afternoon"] if lunch_index == 0 else ["morning", "lunch"]
        if slots_count == 2:
            return ["morning", "afternoon"]
        if slots_count == 3 and has_lunch:
            return ["morning", "lunch", "afternoon"]
        if slots_count == 3:
            return ["morning", "afternoon", "evening"]
        if has_lunch:
            sequence = ["morning", "lunch", "afternoon", "evening", "night"]
            return (sequence + ["night"] * max(0, slots_count - len(sequence)))[:slots_count]
        sequence = ["morning", "afternoon", "evening", "night"]
        return (sequence + ["night"] * max(0, slots_count - len(sequence)))[:slots_count]

    def _normalize_day_slot_labels(self, day: ItineraryDay) -> None:
        self._prioritize_time_sensitive_slots(day.slots)
        sequence = self._slot_sequence_for_day(day.slots)
        for index, slot in enumerate(day.slots):
            next_label = sequence[index] if index < len(sequence) else "night"
            slot.label = next_label
            label_text = SLOT_LABELS.get(next_label, next_label)
            slot.title = f"{label_text}：{slot.poi.name if slot.poi else slot.title.split('：')[-1]}"

    def _apply_adjustment_operations(self, days: list[ItineraryDay], operations: list[dict]) -> list[str]:
        warnings: list[str] = []
        for operation in operations:
            if operation.get("type") != "move_slot":
                continue
            poi_name = str(operation.get("poi_name") or "").strip()
            target_day_number = operation.get("target_day")
            if not poi_name or not isinstance(target_day_number, int):
                continue

            source_day, source_index = self._find_slot_location(
                days,
                poi_name=poi_name,
                source_day_number=operation.get("source_day"),
            )
            if source_day is None or source_index is None:
                warnings.append(f"未找到要移动的地点“{poi_name}”，已跳过该调整。")
                continue

            target_day = self._ensure_day(days, target_day_number)
            if source_day.day == target_day.day:
                warnings.append(f"“{poi_name}”已经在 Day {target_day.day}，无需移动。")
                continue

            moved_slot = source_day.slots.pop(source_index)
            target_label = operation.get("target_label")
            if target_label in PACE_SLOTS["intensive"]:
                moved_slot.label = target_label
                label_text = SLOT_LABELS.get(target_label, target_label)
                moved_slot.title = f"{label_text}：{moved_slot.poi.name if moved_slot.poi else poi_name}"

            insert_index = self._target_insert_index(target_day.slots, moved_slot.label)
            target_day.slots.insert(insert_index, moved_slot)
            self._normalize_day_slot_labels(source_day)
            self._normalize_day_slot_labels(target_day)
            self._refresh_day_totals(days)
        return warnings

    def _find_slot_location(
        self,
        days: list[ItineraryDay],
        poi_name: str,
        source_day_number: int | None,
    ) -> tuple[ItineraryDay | None, int | None]:
        normalized_name = poi_name.strip().lower()
        candidate_days = [day for day in days if day.day == source_day_number] if source_day_number else days
        for day in candidate_days:
            for index, slot in enumerate(day.slots):
                slot_name = slot.poi.name if slot.poi else slot.title
                if normalized_name in slot_name.lower() or slot_name.lower() in normalized_name:
                    return day, index
        return None, None

    def _ensure_day(self, days: list[ItineraryDay], day_number: int) -> ItineraryDay:
        for day in days:
            if day.day == day_number:
                return day

        new_day = ItineraryDay(
            day=day_number,
            title=f"Day {day_number}：临时调整行程",
            focus_districts=[],
            slots=[],
            total_duration_minutes=0,
        )
        days.append(new_day)
        days.sort(key=lambda item: item.day)
        return new_day

    def _target_insert_index(self, slots: list[ItinerarySlot], label: str) -> int:
        order = PACE_SLOTS["intensive"]
        target_order = order.index(label) if label in order else len(order)
        for index, slot in enumerate(slots):
            slot_order = order.index(slot.label) if slot.label in order else len(order)
            if slot_order > target_order:
                return index
        return len(slots)

    def _refresh_day_totals(self, days: list[ItineraryDay]) -> None:
        for day in days:
            day.total_duration_minutes = sum(slot.duration_minutes for slot in day.slots)

    def _cluster_for_district(self, district: str) -> list[str]:
        for cluster in DISTRICT_CLUSTERS:
            if district in cluster:
                return cluster
        return [district]

    def _select_poi_for_slot(
        self,
        slot_name: str,
        candidates: list[POI],
        poi_scores: dict[str, float],
        used_ids: set[str],
        focus_districts: list[str],
        budget_level: str | None,
    ) -> POI | None:
        type_priority = SLOT_TYPE_PRIORITY[slot_name]
        available = [poi for poi in candidates if poi.id not in used_ids]
        if not available:
            return None

        ranked = sorted(
            available,
            key=lambda poi: self._slot_score(poi, slot_name, type_priority, poi_scores, focus_districts, budget_level),
            reverse=True,
        )
        best = ranked[0]
        if self._slot_score(best, slot_name, type_priority, poi_scores, focus_districts, budget_level) <= 0:
            return None
        return best

    def _slot_score(
        self,
        poi: POI,
        slot_name: str,
        type_priority: list[str],
        poi_scores: dict[str, float],
        focus_districts: list[str],
        budget_level: str | None,
    ) -> float:
        score = poi_scores.get(poi.id, 1.0)
        if poi.type in type_priority:
            score += 12 - type_priority.index(poi.type)
        else:
            score -= 8

        if slot_name in poi.recommended_time:
            score += 5
        if slot_name == "lunch" and poi.type == "restaurant":
            score += 8
        if slot_name == "night" and ("night" in poi.recommended_time or "夜景" in poi.tags):
            score += 6
        if poi.district in focus_districts:
            score += 5
        score += self._budget_score(poi.budget_level, budget_level)
        return score

    def _budget_score(self, poi_budget_level: str | None, target_budget_level: str | None) -> int:
        if not target_budget_level:
            return 0
        return BUDGET_SCORE_MAP.get(target_budget_level, {}).get(poi_budget_level or "", 0)

    def _budget_distribution(self, days: list[ItineraryDay]) -> dict[str, int]:
        counts: Counter[str] = Counter()
        for day in days:
            for slot in day.slots:
                if slot.poi and slot.poi.budget_level in BUDGET_LABELS:
                    counts[slot.poi.budget_level] += 1
        return {level: counts.get(level, 0) for level in BUDGET_LABELS}

    def _budget_strategy(self, budget_level: str | None, days: list[ItineraryDay]) -> dict:
        level = budget_level if budget_level in BUDGET_LABELS else "medium"
        distribution = self._budget_distribution(days)
        tips = {
            "low": "已优先选择低预算景点、公共空间、市场与交通友好的路线；若出现中等预算点位，通常用于餐饮或体验平衡。",
            "medium": "已按舒适平衡生成路线，优先中等预算点位，同时保留部分低消费景点控制总体花费。",
            "high": "已允许更多观景台、特色体验、购物与品质消费区域，路线会更偏体验完整度。",
        }
        return {
            "level": level,
            "label": BUDGET_LABELS[level],
            "distribution": distribution,
            "tip": tips[level],
        }

    def _find_replacement(
        self,
        slot_name: str,
        selected_ids: set[str],
        indoor: bool | None = None,
        budget_level: str | None = None,
        dataset_city: str | None = None,
    ) -> POI | None:
        filters = RagFilters(indoor=indoor, budget_level=budget_level)
        query = f"{SLOT_LABELS.get(slot_name, slot_name)} 室内 雨天 低预算"
        results = self.rag_service.search(query=query, top_k=200, filters=filters, exclude_ids=selected_ids)
        results = self._filter_search_items_by_city(results, dataset_city)
        for item in results:
            if item.poi.type in SLOT_TYPE_PRIORITY.get(slot_name, []):
                return item.poi
        return results[0].poi if results else None

    def _build_slot(self, slot_name: str, poi: POI, adjusted: bool = False) -> ItinerarySlot:
        label = SLOT_LABELS.get(slot_name, slot_name)
        prefix = "调整为" if adjusted else "安排"
        return ItinerarySlot(
            label=slot_name,
            title=f"{label}：{poi.name}",
            description=poi.description,
            poi=poi,
            duration_minutes=poi.duration_minutes,
            reason=f"{prefix}{poi.category}，匹配标签：{', '.join(poi.tags[:3])}。",
            transition_hint="同区或相邻区域优先衔接，建议使用地铁、步行或短程出租车。",
        )

    def _day_title(
        self,
        day_number: int,
        focus_districts: list[str],
        slots: list[ItinerarySlot],
        destination: str,
    ) -> str:
        district_text = " / ".join(focus_districts) if focus_districts else destination
        main_tags = []
        for slot in slots:
            if slot.poi:
                main_tags.extend(slot.poi.tags[:2])
        tag_text = "、".join(list(dict.fromkeys(main_tags))[:3])
        return f"Day {day_number}：{destination}展示路线（{district_text}样例） {tag_text}"
