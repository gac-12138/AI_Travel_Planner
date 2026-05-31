from __future__ import annotations

from typing import Any

import httpx

from backend.core.config import get_settings
from backend.models.travel import (
    ImageGenerationRequest,
    ImageGenerationResponse,
    ImagePromptRequest,
    ImagePromptResponse,
)


FIXED_IMAGE_SIZE = "1024x1792"


class ImageService:
    """MiniMax image generation client."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def build_prompt(self, request: ImagePromptRequest) -> ImagePromptResponse:
        scope = self._resolve_scope(request)
        return self._build_local_prompt(request, scope)

    def _build_local_prompt(self, request: ImagePromptRequest, scope: str) -> ImagePromptResponse:
        itinerary = request.itinerary
        days = itinerary.days or []
        prompt_days = self._scoped_prompt_days(request, scope)
        city_name = self._poster_city_title(itinerary.destination)
        theme_title = self._image_title(itinerary, scope, prompt_days)
        subtitle = self._poster_subtitle_for_days(prompt_days) or self._poster_subtitle(itinerary)
        visual_style = self._visual_style(request.style, itinerary.destination)
        colors = self._color_palette(itinerary.destination, visual_style)
        city_scene = self._city_scene(itinerary.destination, prompt_days)
        route_legend = self._route_legend(prompt_days)
        route_colors = self._route_color_instruction(scope, prompt_days)
        day_blocks = "\n\n".join(self._poster_day_block(day, index) for index, day in enumerate(prompt_days, start=1))
        attraction_cards = "\n".join(self._poster_attraction_cards(prompt_days)) or "1.推荐景点：城市地标、街区氛围、代表性画面、简短说明"
        transit_tip = self._transport_tip(prompt_days)
        best_season = self._best_season(itinerary.destination)
        travel_tip = self._travel_tip(prompt_days)
        slogan = self._slogan(itinerary.destination)

        raw_prompt = f"""竖版9:16中文旅行信息图海报，按当前接口尺寸输出。
海报内所有可见文字必须是简体中文，只允许必要数字、DAY、F1963、T-money 等短词。
城市：{city_name}
标题：{theme_title}
副标题：{subtitle}
风格：{visual_style}
配色：{colors}
版式：顶部城市标题和天际线；中间手绘地图和路线图例；下方 Day 信息卡、景点卡、实用信息。
城市背景：{city_scene}
地图：{route_legend}；{route_colors}；景点用编号圆点和箭头连接；加入地标、自然环境、交通元素。

{day_blocks}

景点卡：{attraction_cards}
实用信息：交通{transit_tip}；季节{best_season}；提示{travel_tip}
标语：{slogan}
输出要求：像完整旅行攻略信息图；必须是中文海报；中文清楚可读；文字极少，只用大标题、短标签、时间和景点名；所有文字横向排版；不要英文长句、韩文、拼音、伪文字、乱码、随机符号、密集小字、纯风景图、杂乱拼贴。"""
        prompt = self._truncate_prompt(raw_prompt)

        metadata = {
            "days": len(days),
            "prompt_days": len(prompt_days),
            "style": request.style,
            "template": "generic_cn_route_infographic_compact_v3",
            "prompt_length": len(prompt),
            "scope": scope,
        }
        return ImagePromptResponse(
            prompt=prompt,
            provider="fixed_minimax_image_prompt",
            minimax_parse_status="fixed_template",
            metadata=metadata,
        )

    def _resolve_scope(self, request: ImagePromptRequest) -> str:
        raw_scope = (request.scope or "").lower()
        metadata = request.itinerary.metadata if isinstance(request.itinerary.metadata, dict) else {}
        metadata_scope = str(metadata.get("image_scope") or "").lower()
        if raw_scope in {"day", "single_day"} or metadata_scope == "single_day" or request.day:
            return "day"
        return "trip"

    def _scoped_context_days(self, request: ImagePromptRequest, scope: str) -> list[Any]:
        days = list(request.itinerary.days or [])
        if scope != "day":
            return days
        day_number = request.day
        metadata = request.itinerary.metadata if isinstance(request.itinerary.metadata, dict) else {}
        if not day_number:
            raw_day = metadata.get("image_day")
            day_number = int(raw_day) if str(raw_day).isdigit() else None
        selected = next((day for day in days if day.day == day_number), None)
        return [selected or days[0]] if days else []

    def _scoped_prompt_days(self, request: ImagePromptRequest, scope: str) -> list[Any]:
        days = self._scoped_context_days(request, scope)
        if scope == "day":
            return days[:1]
        return self._prompt_days(days)

    def _image_title(self, itinerary: Any, scope: str, days: list[Any]) -> str:
        city_name = self._poster_city_title(itinerary.destination)
        if scope == "day" and days:
            return f"{city_name} Day {days[0].day} 单日图"
        original_days = itinerary.metadata.get("original_days") if isinstance(itinerary.metadata, dict) else None
        total_days = original_days or len(itinerary.days or [])
        return f"{city_name}{total_days}日全程图"

    def _poster_title(self, itinerary: Any) -> str:
        ai_polish = itinerary.metadata.get("ai_polish", {}) if isinstance(itinerary.metadata, dict) else {}
        headline = ai_polish.get("headline") if isinstance(ai_polish, dict) else None
        if headline:
            return self._clean_text(headline, 28)
        city_name = self._poster_city_title(itinerary.destination)
        return f"{city_name}{len(itinerary.days)}日全程图"

    def _poster_subtitle(self, itinerary: Any) -> str:
        route = " · ".join(
            slot.poi.name
            for day in itinerary.days
            for slot in day.slots
            if slot.poi and slot.poi.name
        )
        return self._clean_text(route or "城市氛围 · 天气状态 · 行程节奏", 32)

    def _poster_subtitle_for_days(self, days: list[Any]) -> str:
        route = " · ".join(
            self._slot_name(slot)
            for day in days
            for slot in list(day.slots or [])[:4]
        )
        return self._clean_text(route, 32) if route else ""

    def _visual_style(self, requested_style: str, destination: str) -> str:
        style_options = ["高级旅行杂志感", "手绘地图风", "城市攻略信息图", "清爽海岸风", "复古明信片风"]
        for option in style_options:
            if option in requested_style:
                return option
        if "釜山" in destination or "Busan" in destination:
            return "清爽海岸风"
        if "首尔" in destination or "Seoul" in destination:
            return "高级旅行杂志感"
        return "城市攻略信息图"

    def _color_palette(self, destination: str, visual_style: str) -> str:
        if visual_style == "清爽海岸风" or "釜山" in destination or "Busan" in destination:
            return "海盐蓝、沙滩米白、珊瑚橙、阳光黄"
        if "首尔" in destination or "Seoul" in destination:
            return "宫墙朱红、松石绿、米白、夜景深蓝"
        if visual_style == "复古明信片风":
            return "复古红、奶油白、墨绿色、金色"
        if visual_style == "手绘地图风":
            return "地图米白、湖水蓝、森林绿、橙红色"
        return "深海蓝、奶油白、日落橙、薄荷绿"

    def _prompt_days(self, days: list[Any]) -> list[Any]:
        """Keep the infographic prompt practical for MiniMax image generation."""
        return list(days[:2])

    def _poster_city_title(self, destination: str) -> str:
        if "釜山" in destination or "Busan" in destination:
            return "釜山"
        if "首尔" in destination or "Seoul" in destination:
            return "首尔"
        return self._clean_text(destination or "城市", 10)

    def _city_scene(self, destination: str, days: list[Any]) -> str:
        text = " ".join(
            [
                destination or "",
                " ".join(
                    self._slot_name(slot)
                    for day in days
                    for slot in list(day.slots or [])[:4]
                ),
                " ".join(
                    (slot.poi.category if slot.poi else "")
                    for day in days
                    for slot in list(day.slots or [])[:4]
                ),
            ]
        )
        if "釜山" in text or "Busan" in text or any(token in text for token in ("海", "港", "桥", "海云台", "松岛")):
            return "海岸城市天际线、蓝色海面、港口、桥梁、灯塔、小船、白云"
        if "首尔" in text or "Seoul" in text or any(token in text for token in ("宫", "汉江", "韩屋", "南山", "明洞")):
            return "宫殿屋檐、现代天际线、汉江、南山塔、街区灯光、树木"
        if any(token in text for token in ("山", "公园", "森林", "湖", "自然")):
            return "城市天际线、山景、公园绿地、湖泊或河流、交通图标"
        return "城市天际线、代表地标、街区道路、河流或绿地、公共交通元素"

    def _route_legend(self, days: list[Any]) -> str:
        if not days:
            return "DAY 1 城市探索线"
        names = [
            f"DAY {index} {self._poster_route_name(day, index)}"
            for index, day in enumerate(days[:2], start=1)
        ]
        return "；".join(names)

    def _route_color_instruction(self, scope: str, days: list[Any]) -> str:
        if scope == "day" or len(days) <= 1:
            return "单日路线使用暖橙色主线"
        return "DAY1暖橙线，DAY2蓝线"

    def _poster_route_name(self, day: Any, display_day: int) -> str:
        title = self._clean_text(day.title or "", 14)
        if title:
            return title
        keywords = self._keywords_for_day(day)
        if "夜景" in keywords:
            return "夜景漫游线"
        if "美食" in keywords or "市场" in keywords:
            return "美食街区线"
        if "自然" in keywords or "公园" in keywords:
            return "自然慢游线"
        if "历史" in keywords or "文化" in keywords:
            return "历史文化线"
        if "购物" in keywords:
            return "购物城市线"
        return f"城市探索线"

    def _poster_day_block(self, day: Any, display_day: int) -> str:
        slots = list(day.slots or [])[:4]
        route = " → ".join(self._slot_name(slot) for slot in slots) or "城市探索路线"
        timeline = "\n".join(
            f"{index} {self._slot_time(slot, slot_index)} {self._slot_name(slot)}"
            for slot_index, (index, slot) in enumerate(
                zip(range((display_day - 1) * 4 + 1, (display_day - 1) * 4 + 1 + len(slots)), slots)
            )
        )
        if not timeline:
            timeline = f"{(display_day - 1) * 4 + 1} 09:00 推荐景点"

        weather = self._poster_weather_text(day, display_day)
        pace = self._poster_pace_text(day, display_day)
        keywords = self._keywords_for_day(day)
        route_name = self._poster_route_name(day, display_day)
        return f"""DAY{display_day}：{route_name}
路线：{route}
时间：{timeline}
天气：{weather}
节奏：{pace}
关键词：{keywords}"""

    def _poster_weather_text(self, day: Any, display_day: int) -> str:
        weather = self._clean_text(day.weather or "", 8)
        if weather:
            return weather
        if display_day == 1:
            return "晴到多云 · 海风明显"
        return "多云间晴 · 体感舒适"

    def _poster_pace_text(self, day: Any, display_day: int) -> str:
        labels = {slot.label for slot in day.slots or []}
        if "evening" in labels or "night" in labels:
            return "上午悠闲 / 中午热闹 / 下午文艺 / 傍晚治愈"
        if "morning" in labels and "afternoon" in labels:
            return "上午充实 / 中午舒展 / 下午慢游 / 傍晚轻松"
        return self._pace_for_day(day)

    def _poster_attraction_cards(self, days: list[Any]) -> list[str]:
        cards: list[str] = []
        number = 1
        for day in days:
            for slot_index, slot in enumerate(list(day.slots or [])[:4]):
                name = self._clean_text(self._slot_name(slot), 10)
                visual = self._clean_text(self._poster_visual_hint(slot), 18)
                cards.append(f"{number}.{name} {self._slot_time(slot, slot_index)}：{visual}")
                number += 1
                if number > 8:
                    return cards
        return cards

    def _poster_visual_hint(self, slot: Any) -> str:
        poi = slot.poi
        text = " ".join(
            [
                str(poi.category if poi else ""),
                " ".join(poi.tags or []) if poi else "",
                str(poi.description if poi else slot.description),
                self._slot_name(slot),
            ]
        )
        if any(token in text for token in ("宫", "宫殿", "古迹", "历史", "传统")):
            return "传统建筑、庭院、文化细节、城市地标感"
        if any(token in text for token in ("寺", "庙", "祈福", "宗教")):
            return "寺庙建筑、祈福灯笼、安静氛围"
        if any(token in text for token in ("江", "河", "湖", "公园", "自然", "山", "森林")):
            return "自然景观、步道、绿地、水面或山景"
        if any(token in text for token in ("美术馆", "博物馆", "艺术", "展览", "设计")):
            return "展览空间、艺术装置、安静观展氛围"
        if any(token in text for token in ("夜景", "灯光", "夜市")):
            return "城市灯光、夜景轮廓、热闹街区"
        if any(token in text for token in ("美食", "餐厅", "小吃", "料理")):
            return "招牌美食、餐桌、街边烟火气"
        if any(token in text for token in ("市场", "海鲜", "札嘎其")):
            return "热闹海鲜市场、港口烟火气、人群"
        if any(token in text for token in ("塔", "观景", "地标")):
            return "城市地标塔、老城区、港湾远景"
        if any(token in text for token in ("文化村", "壁画", "小巷")):
            return "彩色海边房屋、阶梯、小巷、海风"
        if any(token in text for token in ("缆车", "松岛")):
            return "缆车跨海、夕阳、海岸线"
        if any(token in text for token in ("咖啡", "田浦")):
            return "文艺咖啡店、街角、慢旅行氛围"
        if any(token in text for token in ("商圈", "西面", "购物")):
            return "热闹商业街、霓虹招牌、购物美食"
        if any(token in text for token in ("F1963", "展览", "书店", "工业")):
            return "工业风文化空间、红砖、书店展览"
        if any(token in text for token in ("海云台", "蓝线", "列车", "海岸")):
            return "蓝线列车、沿海轨道、治愈夕景"
        return self._clean_text((poi.description if poi else slot.description) or "景点氛围插画", 24)

    def _day_prompt_block(self, day: Any, display_day: int) -> str:
        slots = list(day.slots or [])[:4]
        route = " / ".join(self._slot_name(slot) for slot in slots) or "城市探索路线"
        point_lines = []
        start_number = (display_day - 1) * max(len(slots), 4) + 1
        for index, slot in enumerate(slots, start=start_number):
            point_lines.append(f"{index} {self._slot_name(slot)}")

        if not point_lines:
            point_lines.append(f"{start_number} 推荐景点")

        return f"""【DAY {day.day}】
标题：Day {day.day} {self._clean_text(day.title or "城市路线", 16)}
路线景点：{route}
编号点：
{chr(10).join(point_lines)}
天气：{day.weather or "按当日天气显示"}
节奏：{self._short_pace_for_day(day)}
关键词：{self._keywords_for_day(day)}"""

    def _attraction_card_lines(self, days: list[Any]) -> list[str]:
        lines = []
        number = 1
        for day in days:
            for index, slot in enumerate(list(day.slots or [])[:4]):
                poi = slot.poi
                lines.append(f"{number} {self._slot_name(slot)}")
                number += 1
                if number > 6:
                    return lines
        return lines

    def _transport_tip(self, days: list[Any]) -> str:
        hints = [
            slot.transition_hint.strip()
            for day in days
            for slot in day.slots or []
            if slot.transition_hint and slot.transition_hint.strip()
        ]
        if hints:
            return self._clean_text("；".join(hints[:2]), 56)
        return "优先选择地铁、公交和短距离步行，跨区移动时避开早晚高峰。"

    def _best_season(self, destination: str) -> str:
        if "釜山" in destination or "Busan" in destination:
            return "春季和秋季适合海岸散步，夏季适合海滩与夜景。"
        return "春季和秋季天气舒适，适合城市漫步、拍照和夜景行程。"

    def _travel_tip(self, days: list[Any]) -> str:
        weather_values = {day.weather for day in days if day.weather}
        if any("雨" in value for value in weather_values):
            return "带伞或轻便雨衣，优先把室内景点和咖啡馆作为雨天缓冲点。"
        return "穿舒适鞋，热门景点尽量上午出发，傍晚留给夜景和轻松散步。"

    def _slogan(self, destination: str) -> str:
        return f"把{destination}走成一张会发光的旅行地图。"

    def _slot_name(self, slot: Any) -> str:
        if slot.poi and slot.poi.name:
            return slot.poi.name
        return self._clean_text(slot.title or "推荐景点", 18)

    def _slot_time(self, slot: Any, index: int) -> str:
        label_times = {
            "morning": "09:00",
            "lunch": "12:30",
            "afternoon": "14:30",
            "evening": "19:00",
            "night": "21:30",
        }
        if slot.label in label_times:
            return label_times[slot.label]
        fallback_times = ["09:00", "11:00", "13:30", "15:30", "18:30", "20:30"]
        return fallback_times[index % len(fallback_times)]

    def _pace_for_day(self, day: Any) -> str:
        labels = {slot.label for slot in day.slots or []}
        parts = []
        if "morning" in labels:
            parts.append("上午地标打卡")
        if "lunch" in labels:
            parts.append("中午美食补给")
        if "afternoon" in labels:
            parts.append("下午街区漫步")
        if "evening" in labels or "night" in labels:
            parts.append("傍晚夜景收尾")
        return " / ".join(parts or ["全天轻松探索"])

    def _short_pace_for_day(self, day: Any) -> str:
        labels = {slot.label for slot in day.slots or []}
        if ("evening" in labels or "night" in labels) and ("morning" in labels or "afternoon" in labels):
            return "日游 + 夜景"
        if "evening" in labels or "night" in labels:
            return "夜景慢游"
        if "lunch" in labels:
            return "美食漫步"
        return "轻松探索"

    def _keywords_for_day(self, day: Any) -> str:
        keywords: list[str] = []
        for slot in day.slots or []:
            poi = slot.poi
            if not poi:
                continue
            if poi.category:
                keywords.append(poi.category)
            keywords.extend(poi.tags or [])
        unique_keywords = []
        for keyword in keywords:
            cleaned = self._clean_text(keyword, 8)
            if cleaned and cleaned not in unique_keywords:
                unique_keywords.append(cleaned)
        return " · ".join((unique_keywords or ["城市", "路线", "天气", "攻略"])[:4])

    def _clean_text(self, value: Any, limit: int) -> str:
        text = " ".join(str(value or "").replace("\n", " ").split())
        if len(text) <= limit:
            return text
        return text[: limit - 1] + "…"

    def generate_image(self, request: ImageGenerationRequest) -> ImageGenerationResponse:
        request = request.model_copy(update={"size": FIXED_IMAGE_SIZE})
        prompt_response = self.build_prompt(request)
        prompt = self._truncate_prompt(prompt_response.prompt)
        metadata: dict[str, Any] = {
            **prompt_response.metadata,
            "model": self.settings.minimax_image_model,
            "size": request.size,
            "minimax_parse_status": prompt_response.minimax_parse_status,
            "prompt_length": len(prompt),
            "prompt_provider": prompt_response.provider,
        }

        if not self.settings.minimax_api_key:
            return ImageGenerationResponse(
                status="not_configured",
                prompt=prompt,
                image_url=None,
                message="MiniMax API Key 未配置，无法生成图片。",
                metadata=metadata,
            )

        return self._generate_with_minimax(prompt, request, metadata)

    def _generate_with_minimax(
        self,
        prompt: str,
        request: ImageGenerationRequest,
        metadata: dict[str, Any],
    ) -> ImageGenerationResponse:
        metadata.update({"api_provider": "minimax"})

        payload = {
            "model": self.settings.minimax_image_model,
            "prompt": prompt,
            "response_format": "url",
            "n": 1,
            "prompt_optimizer": False,
        }
        if self._uses_aspect_ratio_only_model():
            payload["aspect_ratio"] = self._aspect_ratio_from_size(request.size)
        elif dimensions := self._parse_size(request.size):
            payload.update({"width": dimensions[0], "height": dimensions[1]})
        else:
            payload["aspect_ratio"] = self._aspect_ratio_from_size(request.size)

        last_error: Exception | None = None
        tried_urls: list[str] = []
        for image_url_endpoint in self._image_generation_urls():
            tried_urls.append(image_url_endpoint)
            try:
                with httpx.Client(timeout=self.settings.minimax_image_timeout_seconds) as client:
                    response = client.post(
                        image_url_endpoint,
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
                    raise RuntimeError(base_resp.get("status_msg") or "MiniMax image generation returned an error.")

                image_url = self._extract_image_url(data)
                image_base64 = self._extract_image_base64(data)
                if not image_url and not image_base64:
                    raise RuntimeError("MiniMax image response did not include image data.")

                metadata.update(
                    {
                        "id": data.get("id"),
                        "request_url": image_url_endpoint,
                        "response_metadata": data.get("metadata") or {},
                        "expires_note": "MiniMax URL response normally expires in 24 hours.",
                    }
                )
                return ImageGenerationResponse(
                    status="succeeded",
                    prompt=prompt,
                    image_url=image_url,
                    image_base64=image_base64,
                    provider="minimax_image_generation",
                    message="MiniMax 图片生成成功。",
                    metadata=metadata,  
                )
            except Exception as exc:
                last_error = exc
                if not self._is_retryable_endpoint_error(exc):
                    break

        safe_error = self._clean_text(last_error, 120) if last_error else "Unknown MiniMax image generation error."
        metadata["error"] = safe_error
        metadata["tried_urls"] = tried_urls
        return ImageGenerationResponse(
            status="failed",
            prompt=prompt,
            image_url=None,
            provider="minimax_image_generation",
            message=f"MiniMax 图片生成失败：{safe_error}",
            metadata=metadata,
        )

    def _image_generation_urls(self) -> list[str]:
        primary = self._normalize_image_generation_url(self.settings.minimax_image_api_base)
        fallback_bases = ["https://api.minimaxi.com/v1", "https://api.minimax.io/v1"]
        urls = [primary]
        for base in fallback_bases:
            candidate = self._normalize_image_generation_url(base)
            if candidate not in urls:
                urls.append(candidate)
        return urls

    def _normalize_image_generation_url(self, base_url: str) -> str:
        base = base_url.rstrip("/")
        if base.endswith("/image_generation"):
            return base
        if base.endswith("/v1"):
            return f"{base}/image_generation"
        return f"{base}/v1/image_generation"

    def _is_retryable_endpoint_error(self, exc: Exception) -> bool:
        message = str(exc).lower()
        return any(
            pattern in message
            for pattern in (
                "invalid api key",
                "unauthorized",
                "forbidden",
                "401",
                "403",
                "404",
                "not found",
            )
        )

    def _uses_aspect_ratio_only_model(self) -> bool:
        model = str(self.settings.minimax_image_model or "").lower()
        return model.endswith("-live")

    def _truncate_prompt(self, prompt: str, limit: int = 1200) -> str:
        cleaned_lines = [" ".join(line.split()) for line in prompt.splitlines()]
        cleaned = "\n".join(line for line in cleaned_lines if line)
        if len(cleaned) <= limit:
            return cleaned
        required_tail = (
            "输出要求：必须是简体中文海报，中文清楚可读；可保留数字、DAY、F1963、T-money 等短词；"
            "禁止英文长句、韩文、拼音、乱码、假字母和无意义英文；路线清晰，编号明确，不要密集小字。"
        )
        head_limit = max(650, limit - len(required_tail) - 8)
        return cleaned[:head_limit].rstrip() + "\n...\n" + required_tail

    def _parse_size(self, size: str) -> tuple[int, int] | None:
        try:
            width_text, height_text = size.lower().split("x", 1)
            width = int(width_text.strip())
            height = int(height_text.strip())
        except (AttributeError, ValueError):
            return None

        if not (512 <= width <= 2048 and 512 <= height <= 2048):
            return None
        if width % 8 != 0 or height % 8 != 0:
            return None
        return width, height

    def _aspect_ratio_from_size(self, size: str) -> str:
        dimensions = self._parse_size(size)
        if not dimensions:
            return "2:3"

        width, height = dimensions
        ratio = width / height
        allowed = {
            "1:1": 1,
            "16:9": 16 / 9,
            "4:3": 4 / 3,
            "3:2": 3 / 2,
            "2:3": 2 / 3,
            "3:4": 3 / 4,
            "9:16": 9 / 16,
            "21:9": 21 / 9,
        }
        return min(allowed, key=lambda key: abs(allowed[key] - ratio))

    def _extract_image_url(self, data: dict[str, Any]) -> str | None:
        data_section = data.get("data") or {}
        images = data_section.get("image_urls") or data_section.get("images") or data.get("image_urls") or []
        if not images:
            return None
        first = images[0]
        if isinstance(first, dict):
            return first.get("url") or first.get("image_url")
        return str(first)

    def _extract_image_base64(self, data: dict[str, Any]) -> str | None:
        data_section = data.get("data") or {}
        images = data_section.get("image_base64") or data.get("image_base64") or []
        if not images:
            return None
        first = images[0]
        if isinstance(first, dict):
            return first.get("base64") or first.get("image_base64")
        return str(first)
