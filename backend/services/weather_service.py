from __future__ import annotations

from typing import Any

from backend.core.config import get_settings

try:
    from uapi import UapiClient
    from uapi.errors import UapiError
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    UapiClient = None

    class UapiError(Exception):
        pass


class WeatherService:
    """UAPI weather client.

    The SDK call mirrors the project screenshot:
    client.misc.get_misc_weather(city=..., adcode="", extended=False,
    forecast=..., hourly=False, minutely=False, indices=False, lang="zh")
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.weather_api_key)

    @property
    def is_sdk_available(self) -> bool:
        return UapiClient is not None

    def get_weather(self, city: str, days: int = 1) -> dict[str, Any]:
        if not self.is_configured:
            return {
                "city": city,
                "available": False,
                "provider": "uapis",
                "message": "天气 API Key 尚未配置。",
                "daily": [],
            }

        if not self.is_sdk_available:
            return {
                "city": city,
                "available": False,
                "provider": "uapis",
                "message": "uapi-sdk-python 尚未安装，请先安装后重启后端。",
                "daily": [],
            }

        try:
            client = UapiClient(self.settings.weather_api_base, token=self.settings.weather_api_key)
            result = client.misc.get_misc_weather(
                city=city,
                adcode="",
                extended=False,
                forecast=days > 1,
                hourly=False,
                minutely=False,
                indices=False,
                lang="zh",
            )
        except UapiError as exc:
            return self._error_response(city, f"UAPI error: {exc}")
        except Exception as exc:
            return self._error_response(city, f"Weather request failed: {exc}")

        payload = self._to_plain_data(result)
        daily = self._extract_daily_weather(payload, days)
        current = daily[0]["weather"] if daily else self._normalize_condition(self._find_condition(payload))
        current_temperature = self._find_number(payload, ("temperature", "temp", "current_temp"))
        if not daily and current:
            daily = [
                {
                    "day": 1,
                    "weather": current,
                    "temperature": current_temperature,
                }
            ]

        self._add_clothing_tips(daily, current=current, current_temperature=current_temperature)

        return {
            "city": city,
            "available": bool(current or daily),
            "provider": "uapis",
            "current": current,
            "current_temperature": current_temperature,
            "temp_max": self._find_number(payload, ("temp_max", "temperature_max", "max_temp")),
            "temp_min": self._find_number(payload, ("temp_min", "temperature_min", "min_temp")),
            "clothing_tip": daily[0].get("clothing_tip") if daily else "",
            "daily": daily,
            "message": "天气 API 已接入。" if current or daily else "天气 API 已返回，但未识别到天气状态。",
            "raw_summary": self._summarize_payload(payload),
        }

    def _error_response(self, city: str, message: str) -> dict[str, Any]:
        return {
            "city": city,
            "available": False,
            "provider": "uapis",
            "message": message,
            "daily": [],
        }

    def _to_plain_data(self, result: Any) -> Any:
        if hasattr(result, "model_dump"):
            return result.model_dump()
        if hasattr(result, "dict"):
            return result.dict()
        if hasattr(result, "to_dict"):
            return result.to_dict()
        return result

    def _extract_daily_weather(self, payload: Any, days: int) -> list[dict[str, Any]]:
        candidates = self._find_list_candidates(payload)
        for candidate in candidates:
            daily: list[dict[str, Any]] = []
            for index, item in enumerate(candidate[:days], start=1):
                condition = self._normalize_condition(self._find_condition(item))
                if condition:
                    entry: dict[str, Any] = {"day": index, "weather": condition}
                    if isinstance(item, dict):
                        if date := item.get("date"):
                            entry["date"] = date
                        if week := item.get("week"):
                            entry["week"] = week

                    temperature = self._find_number(item, ("temperature", "temp", "avg_temp"))
                    temp_max = self._find_number(item, ("temp_max", "temperature_max", "max_temp", "daytemp"))
                    temp_min = self._find_number(item, ("temp_min", "temperature_min", "min_temp", "nighttemp"))
                    if temperature is not None:
                        entry["temperature"] = temperature
                    if temp_max is not None:
                        entry["temp_max"] = temp_max
                    if temp_min is not None:
                        entry["temp_min"] = temp_min
                    daily.append(entry)
            if daily:
                return daily
        return []

    def _find_list_candidates(self, value: Any) -> list[list[Any]]:
        if isinstance(value, list):
            return [value]
        if not isinstance(value, dict):
            return []

        candidates: list[list[Any]] = []
        for key, item in value.items():
            key_text = str(key).lower()
            if isinstance(item, list) and any(token in key_text for token in ("forecast", "daily", "casts", "weather")):
                candidates.append(item)
            elif isinstance(item, (dict, list)):
                candidates.extend(self._find_list_candidates(item))
        return candidates

    def _find_condition(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            for item in value:
                condition = self._find_condition(item)
                if condition:
                    return condition
            return ""
        if not isinstance(value, dict):
            return ""

        preferred_keys = (
            "weather",
            "condition",
            "text",
            "weather_text",
            "phenomena",
            "weather_day",
            "weather_night",
            "dayweather",
            "nightweather",
            "wea",
        )
        for key in preferred_keys:
            if key in value and isinstance(value[key], str):
                return value[key]
        for item in value.values():
            condition = self._find_condition(item)
            if condition:
                return condition
        return ""

    def _normalize_condition(self, condition: str) -> str:
        text = condition.strip()
        if not text:
            return ""
        if "雪" in text:
            return "下雪"
        if any(token in text for token in ("雨", "阵雨", "雷阵雨", "暴雨", "小雨", "中雨", "大雨")):
            return "下雨"
        if "多云" in text:
            return "多云"
        if any(token in text for token in ("阴", "霾", "雾", "沙尘")):
            return "阴天"
        if "晴" in text:
            return "晴天"
        return ""

    def _find_number(self, value: Any, keys: tuple[str, ...]) -> float | int | None:
        if isinstance(value, list):
            for item in value:
                number = self._find_number(item, keys)
                if number is not None:
                    return number
            return None
        if not isinstance(value, dict):
            return None

        normalized_keys = {key.lower() for key in keys}
        for key, item in value.items():
            if str(key).lower() in normalized_keys:
                number = self._coerce_number(item)
                if number is not None:
                    return number
        for item in value.values():
            if isinstance(item, (dict, list)):
                number = self._find_number(item, keys)
                if number is not None:
                    return number
        return None

    def _coerce_number(self, value: Any) -> float | int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return round(value, 1)
        if isinstance(value, str):
            text = value.strip().replace("℃", "").replace("°C", "").replace("度", "")
            try:
                return round(float(text), 1)
            except ValueError:
                return None
        return None

    def _add_clothing_tips(
        self,
        daily: list[dict[str, Any]],
        current: str,
        current_temperature: float | int | None,
    ) -> None:
        for index, item in enumerate(daily):
            if "clothing_tip" in item:
                continue
            weather = str(item.get("weather") or current or "")
            temp_max = self._coerce_number(item.get("temp_max"))
            temp_min = self._coerce_number(item.get("temp_min"))
            temperature = self._coerce_number(item.get("temperature"))
            if temperature is None and index == 0:
                temperature = current_temperature
            item["clothing_tip"] = self._build_clothing_tip(weather, temperature, temp_min, temp_max)

    def _build_clothing_tip(
        self,
        weather: str,
        temperature: float | int | None,
        temp_min: float | int | None,
        temp_max: float | int | None,
    ) -> str:
        reference_high = temp_max if temp_max is not None else temperature
        reference_low = temp_min if temp_min is not None else temperature

        weather_tip = ""
        if weather == "下雨":
            weather_tip = "有雨，带伞或轻便雨衣，鞋子选防滑款"
        elif weather == "下雪":
            weather_tip = "下雪，穿保暖外套，备围巾手套和防滑鞋"
        elif weather == "晴天":
            weather_tip = "晴天日照强，建议带帽子或墨镜并注意防晒"

        temp_tip = ""
        if reference_high is not None and reference_high >= 30:
            temp_tip = "气温偏高，穿透气短袖，注意补水"
        elif reference_low is not None and reference_low <= 5:
            temp_tip = "气温很低，穿羽绒服或厚外套"
        elif reference_low is not None and reference_low <= 12:
            temp_tip = "早晚偏冷，建议针织衫加外套"
        elif reference_low is not None and reference_low <= 18:
            temp_tip = "温差明显，短袖或薄上衣外搭轻便外套"
        elif reference_high is not None and reference_high <= 26:
            temp_tip = "适合轻便穿搭，长袖或薄外套即可"

        tips = [tip for tip in (weather_tip, temp_tip) if tip]
        if tips:
            return "；".join(tips) + "。"
        return "天气较稳定，穿舒适便走的衣服和鞋子即可。"

    def _summarize_payload(self, payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            return {"type": type(payload).__name__}

        summary: dict[str, Any] = {}
        for key in (
            "city",
            "province",
            "weather",
            "temperature",
            "temp_max",
            "temp_min",
            "humidity",
            "winddirection",
            "windpower",
        ):
            if key in payload:
                summary[key] = payload[key]
        if "data" in payload and isinstance(payload["data"], dict):
            for key in ("city", "weather", "temperature", "humidity"):
                if key in payload["data"]:
                    summary[key] = payload["data"][key]
        if "forecast" in payload and isinstance(payload["forecast"], list):
            summary["forecast_days"] = len(payload["forecast"])
        return summary
