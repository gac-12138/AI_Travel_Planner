from __future__ import annotations

import json
from pathlib import Path

from backend.core.config import get_settings
from backend.models.travel import POI, RagFilters, RagSearchItem
from backend.utils.text import contains_any, normalize_text, split_keywords


class RAGService:
    def __init__(self, data_path: Path | None = None) -> None:
        settings = get_settings()
        self.data_path = data_path or settings.rag_data_path
        self._pois: list[POI] = []
        self.reload()

    @property
    def total(self) -> int:
        return len(self._pois)

    def reload(self) -> int:
        if not self.data_path.exists():
            self._pois = []
            return 0

        raw_items = json.loads(self.data_path.read_text(encoding="utf-8"))
        if not isinstance(raw_items, list):
            raise ValueError(f"RAG data must be a JSON array: {self.data_path}")

        self._pois = [POI(**item) for item in raw_items]
        return len(self._pois)

    def get_by_id(self, poi_id: str) -> POI | None:
        return next((poi for poi in self._pois if poi.id == poi_id), None)

    def list_pois(self, filters: RagFilters | None = None, limit: int | None = None) -> list[POI]:
        pois = [poi for poi in self._pois if self._matches_filters(poi, filters)]
        return pois[:limit] if limit else pois

    def search(
        self,
        query: str,
        top_k: int = 8,
        filters: RagFilters | None = None,
        exclude_ids: set[str] | None = None,
    ) -> list[RagSearchItem]:
        exclude_ids = exclude_ids or set()
        tokens = split_keywords(query)
        query_text = normalize_text(query)
        results: list[RagSearchItem] = []

        for poi in self._pois:
            if poi.id in exclude_ids or not self._matches_filters(poi, filters):
                continue

            score, matched_fields = self._score_poi(poi, tokens, query_text)
            if score > 0 or not tokens:
                results.append(RagSearchItem(poi=poi, score=score or 1.0, matched_fields=matched_fields))

        results.sort(key=lambda item: (item.score, -item.poi.duration_minutes), reverse=True)
        return results[:top_k]

    def _matches_filters(self, poi: POI, filters: RagFilters | None) -> bool:
        if not filters:
            return True

        if filters.district and filters.district not in poi.district:
            return False
        if filters.type and filters.type != poi.type:
            return False
        if filters.category and filters.category not in poi.category:
            return False
        if filters.budget_level and filters.budget_level != poi.budget_level:
            return False
        if filters.indoor is not None and filters.indoor != poi.indoor:
            return False
        if filters.recommended_time and filters.recommended_time not in poi.recommended_time:
            return False
        return True

    def _score_poi(self, poi: POI, tokens: list[str], query_text: str) -> tuple[float, list[str]]:
        score = 0.0
        matched_fields: set[str] = set()

        name = normalize_text(poi.name)
        name_en = normalize_text(poi.name_en)
        district = normalize_text(poi.district)
        category = normalize_text(poi.category)
        description = normalize_text(poi.description)
        tags = [normalize_text(tag) for tag in poi.tags]
        poi_type = normalize_text(poi.type)

        for token in tokens:
            if token in name:
                score += 8
                matched_fields.add("name")
            if name_en and token in name_en:
                score += 7
                matched_fields.add("name_en")
            if token in district:
                score += 5
                matched_fields.add("district")
            if token in category:
                score += 5
                matched_fields.add("category")
            if any(token in tag or tag in token for tag in tags):
                score += 6
                matched_fields.add("tags")
            if token in description:
                score += 3
                matched_fields.add("description")
            if token == poi_type:
                score += 2
                matched_fields.add("type")

        semantic_score, semantic_fields = self._semantic_score(poi, query_text)
        score += semantic_score
        matched_fields.update(semantic_fields)

        return score, sorted(matched_fields)

    def _semantic_score(self, poi: POI, query_text: str) -> tuple[float, set[str]]:
        score = 0.0
        fields: set[str] = set()

        if not query_text:
            return score, fields

        tag_text = " ".join(poi.tags)

        if contains_any(query_text, ["雨", "下雨", "室内", "避雨"]) and poi.indoor:
            score += 4
            fields.add("indoor")
        if contains_any(query_text, ["美食", "吃", "餐厅", "小吃", "市场"]) and poi.type == "restaurant":
            score += 5
            fields.add("type")
        if contains_any(query_text, ["购物", "买", "商场", "百货"]) and poi.type == "shopping":
            score += 5
            fields.add("type")
        if contains_any(query_text, ["咖啡", "下午茶"]) and poi.type == "cafe":
            score += 5
            fields.add("type")
        if contains_any(query_text, ["夜景", "晚上", "夜生活"]) and (
            "night" in poi.recommended_time or "evening" in poi.recommended_time or "夜景" in tag_text
        ):
            score += 4
            fields.add("recommended_time")
        if contains_any(query_text, ["历史", "传统", "文化", "宫殿"]) and (
            poi.type == "attraction" or contains_any(tag_text, ["历史", "传统", "文化", "宫殿"])
        ):
            score += 4
            fields.add("tags")
        if contains_any(query_text, ["亲子", "家庭", "孩子"]) and contains_any(tag_text, ["亲子", "家庭", "公园"]):
            score += 4
            fields.add("tags")
        if contains_any(query_text, ["便宜", "低预算", "省钱"]) and poi.budget_level == "low":
            score += 3
            fields.add("budget_level")

        return score, fields
