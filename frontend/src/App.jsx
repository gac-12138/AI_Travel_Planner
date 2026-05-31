import { useEffect, useState } from "react";
import {
  Camera,
  Cloud,
  CloudRain,
  CloudSnow,
  CloudSun,
  Coins,
  Coffee,
  Compass,
  Download,
  Footprints,
  Gauge,
  Gem,
  Landmark,
  Leaf,
  Moon,
  Image as ImageIcon,
  Layers3,
  Loader2,
  MapPin,
  MessageSquare,
  Plane,
  RefreshCw,
  Route,
  Send,
  Shirt,
  ShoppingBag,
  Sparkles,
  Sprout,
  Utensils,
  Wallet,
  WandSparkles,
  Zap,
} from "lucide-react";
import { adjustTravelPlan, askTravelAssistant, createTravelPlan, generateImage } from "./services/api";
import { buildDemoPlan, demoPlan } from "./mockData";

const fallbackStyleOptions = ["历史", "美食", "夜景", "购物", "咖啡馆", "自然", "拍照", "约会"];
const styleIconMap = [
  { keys: ["历史", "文化", "宫殿", "传统", "韩屋", "建筑"], icon: Landmark, tone: "amber" },
  { keys: ["美食", "市场", "韩餐", "小吃"], icon: Utensils, tone: "coral" },
  { keys: ["夜景", "夜生活", "酒吧"], icon: Moon, tone: "navy" },
  { keys: ["购物", "商场", "百货", "潮流"], icon: ShoppingBag, tone: "violet" },
  { keys: ["咖啡馆", "文艺"], icon: Coffee, tone: "mint" },
  { keys: ["自然", "公园", "汉江", "野餐", "散步"], icon: Leaf, tone: "green" },
  { keys: ["拍照", "观景", "网红"], icon: Camera, tone: "blue" },
  { keys: ["约会", "情侣"], icon: Sparkles, tone: "coral" },
];
const styleAlias = {};
const budgetOptions = [
  {
    label: "经济",
    value: "low",
    caption: "省钱路线",
    icon: Coins,
    tone: "green",
    impact: "生成时优先选择免费或低消费景点、传统市场、公共空间和公共交通友好的路线。",
  },
  {
    label: "中等",
    value: "medium",
    caption: "舒适平衡",
    icon: Wallet,
    tone: "amber",
    impact: "生成时平衡体验和花费，优先中等预算点位，并保留部分低消费景点控制总成本。",
  },
  {
    label: "豪华",
    value: "high",
    caption: "品质体验",
    icon: Gem,
    tone: "violet",
    impact: "生成时允许更多观景台、特色体验、购物和品质消费区域，路线更偏完整体验。",
  },
];
const paceOptions = [
  { label: "轻松", value: "relaxed", caption: "慢慢逛", icon: Sprout, tone: "mint" },
  { label: "适中", value: "balanced", caption: "节奏刚好", icon: Footprints, tone: "blue" },
  { label: "紧凑", value: "intensive", caption: "多打卡", icon: Zap, tone: "coral" },
];

const slotTime = {
  morning: ["08:30", "10:30"],
  lunch: ["12:00", "13:00"],
  afternoon: ["14:00", "16:00"],
  evening: ["19:00", "21:00"],
  night: ["21:30", "23:00"],
};

const dayTimeTemplates = {
  1: [["09:30", "11:30"]],
  2: [
    ["09:30", "11:30"],
    ["14:00", "16:00"],
  ],
  3: [
    ["09:00", "11:00"],
    ["14:00", "16:00"],
    ["19:00", "21:00"],
  ],
  4: [
    ["09:00", "10:45"],
    ["12:00", "13:15"],
    ["14:30", "16:30"],
    ["19:00", "21:00"],
  ],
  5: [
    ["08:30", "10:15"],
    ["11:30", "12:45"],
    ["14:00", "15:45"],
    ["17:00", "18:30"],
    ["20:00", "22:00"],
  ],
};

function toClock(totalMinutes) {
  const hours = Math.floor(totalMinutes / 60)
    .toString()
    .padStart(2, "0");
  const minutes = (totalMinutes % 60).toString().padStart(2, "0");
  return `${hours}:${minutes}`;
}

function buildDayTimeRanges(slots = []) {
  const template = dayTimeTemplates[slots.length];
  if (template) return template;

  const startAt = 8 * 60 + 30;
  const stayMinutes = slots.length > 6 ? 70 : 85;
  const gapMinutes = slots.length > 6 ? 25 : 35;
  return slots.map((_, index) => {
    const start = startAt + index * (stayMinutes + gapMinutes);
    return [toClock(start), toClock(start + stayMinutes)];
  });
}

const budgetText = {
  low: "低",
  medium: "中等",
  high: "高",
};

const budgetFitText = {
  matched: "匹配预算",
  economical: "低消费",
  elevated: "品质项",
  over: "可能超预算",
  neutral: "预算参考",
};

function getBudgetFit(poiBudgetLevel, targetBudgetLevel) {
  if (!poiBudgetLevel || !targetBudgetLevel) return { tone: "neutral", label: budgetFitText.neutral };
  if (poiBudgetLevel === targetBudgetLevel) return { tone: "good", label: budgetFitText.matched };
  if (targetBudgetLevel === "low" && poiBudgetLevel === "high") return { tone: "warn", label: budgetFitText.over };
  if (targetBudgetLevel === "low" && poiBudgetLevel === "medium") return { tone: "neutral", label: budgetFitText.elevated };
  if (targetBudgetLevel === "high" && poiBudgetLevel === "low") return { tone: "good", label: budgetFitText.economical };
  return { tone: "neutral", label: budgetFitText.neutral };
}

const weatherOptions = {
  晴天: { icon: CloudSun, tone: "sunny" },
  下雨: { icon: CloudRain, tone: "rainy" },
  多云: { icon: Cloud, tone: "cloudy" },
  阴天: { icon: Cloud, tone: "overcast" },
  下雪: { icon: CloudSnow, tone: "snowy" },
};

const weatherAlias = {
  sunny: "晴天",
  clear: "晴天",
  rain: "下雨",
  rainy: "下雨",
  showers: "下雨",
  cloud: "多云",
  cloudy: "多云",
  partly_cloudy: "多云",
  overcast: "阴天",
  snow: "下雪",
  snowy: "下雪",
};
const weatherPreviewCycle = ["晴天", "多云", "下雨", "阴天", "下雪"];

function normalizePlan(plan) {
  if (!plan?.days?.length) {
    return demoPlan;
  }
  return plan;
}

function buildPayload(form) {
  return {
    destination: form.destination.trim(),
    days: Number(form.days),
    budget_level: form.budget,
    interests: form.interests,
    travel_style: form.interests.join("、"),
    pace: form.pace,
    notes: form.notes.trim(),
  };
}

function normalizeWeather(value) {
  if (!value) return "";
  const raw = typeof value === "string" ? value : value.condition || value.label || value.type || value.weather;
  const normalized = String(raw || "").trim();
  return weatherOptions[normalized] ? normalized : weatherAlias[normalized.toLowerCase()] || "";
}

function readNumber(value, keys) {
  if (!value || typeof value !== "object") return null;
  for (const key of keys) {
    const raw = value[key];
    if (raw === undefined || raw === null || raw === "") continue;
    const parsed = Number(String(raw).replace("℃", "").replace("°C", "").replace("度", ""));
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

function formatTemperature(value) {
  if (value === undefined || value === null || value === "") return "";
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return "";
  return `${Math.round(parsed)}°C`;
}

function getTemperatureText(dailyItem, weatherInfo, index) {
  const tempMax = readNumber(dailyItem, ["temp_max", "temperature_max", "max_temp"]);
  const tempMin = readNumber(dailyItem, ["temp_min", "temperature_min", "min_temp"]);
  if (tempMax !== null && tempMin !== null) {
    return `${Math.round(tempMin)}-${Math.round(tempMax)}°C`;
  }

  const dailyTemp = readNumber(dailyItem, ["temperature", "temp", "avg_temp"]);
  if (dailyTemp !== null) return formatTemperature(dailyTemp);

  if (index === 0) {
    return formatTemperature(weatherInfo?.current_temperature ?? weatherInfo?.temperature ?? weatherInfo?.raw_summary?.temperature);
  }
  return "";
}

function formatWeatherDate(dailyItem) {
  if (!dailyItem || typeof dailyItem !== "object") return "";
  const rawDate = dailyItem.date || dailyItem.day_date || dailyItem.fxDate || dailyItem.report_date;
  if (!rawDate) return "";

  const dateText = String(rawDate);
  const match = dateText.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})/);
  const formatted = match
    ? `${Number(match[1])}年${Number(match[2])}月${Number(match[3])}日`
    : dateText;
  const week = dailyItem.week || dailyItem.weekday || "";
  return week ? `${formatted} ${week}` : formatted;
}

const weekText = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];

function fallbackWeatherDate(index) {
  const date = new Date();
  date.setDate(date.getDate() + index);
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日 ${weekText[date.getDay()]}`;
}

function shortWeatherDate(dateText, index) {
  const text = String(dateText || "").trim();
  if (!text) {
    const date = new Date();
    date.setDate(date.getDate() + index);
    return `${date.getMonth() + 1}月${date.getDate()}日 ${weekText[date.getDay()]}`;
  }

  let match = text.match(/(\d{4})年(\d{1,2})月(\d{1,2})日(?:\s*(星期.|周.))?/);
  if (match) {
    const week = match[4] ? match[4].replace("星期", "周") : "";
    return `${Number(match[2])}月${Number(match[3])}日${week ? ` ${week}` : ""}`;
  }

  match = text.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})/);
  if (match) {
    const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
    return `${Number(match[2])}月${Number(match[3])}日 ${weekText[date.getDay()]}`;
  }

  return text;
}

function buildClothingTip(label, dailyItem, weatherInfo, index) {
  if (dailyItem?.clothing_tip) return dailyItem.clothing_tip;

  const tempMax = readNumber(dailyItem, ["temp_max", "temperature_max", "max_temp"]);
  const tempMin = readNumber(dailyItem, ["temp_min", "temperature_min", "min_temp"]);
  const dailyTemp = readNumber(dailyItem, ["temperature", "temp", "avg_temp"]);
  const currentTemp =
    index === 0
      ? readNumber(weatherInfo || {}, ["current_temperature", "temperature"]) ??
        readNumber(weatherInfo?.raw_summary || {}, ["temperature"])
      : null;
  const referenceHigh = tempMax ?? dailyTemp ?? currentTemp;
  const referenceLow = tempMin ?? dailyTemp ?? currentTemp;

  const tips = [];
  if (label === "下雨") tips.push("有雨，建议带伞或轻便雨衣，鞋子选防滑款");
  if (label === "下雪") tips.push("下雪，建议穿厚外套，备围巾手套和防滑鞋");
  if (label === "晴天") tips.push("晴天日照强，建议带帽子或墨镜并注意防晒");

  if (referenceHigh !== null && referenceHigh >= 30) {
    tips.push("气温偏高，穿透气短袖并注意补水");
  } else if (referenceLow !== null && referenceLow <= 5) {
    tips.push("气温很低，穿羽绒服或厚外套");
  } else if (referenceLow !== null && referenceLow <= 12) {
    tips.push("早晚偏冷，建议针织衫加外套");
  } else if (referenceLow !== null && referenceLow <= 18) {
    tips.push("温差明显，短袖或薄上衣外搭轻便外套");
  } else if (referenceHigh !== null && referenceHigh <= 26) {
    tips.push("适合轻便穿搭，长袖或薄外套即可");
  }

  return tips.length ? `${tips.join("；")}。` : "天气较稳定，穿舒适便走的衣服和鞋子即可。";
}

function getDayWeather(day, index, plan) {
  const dailyWeather = plan.metadata?.daily_weather || plan.metadata?.weather?.daily || [];
  const dailyItem = Array.isArray(dailyWeather)
    ? dailyWeather.find((item) => item?.day === day.day) || dailyWeather[index]
    : null;
  const weatherInfo = plan.metadata?.weather || {};
  const fromDay = normalizeWeather(day.weather || day.weather_condition || day.weather_status);
  const fromMetadata = normalizeWeather(dailyItem);
  const label = fromDay || fromMetadata || weatherPreviewCycle[index % weatherPreviewCycle.length];
  const temperatureText = getTemperatureText(dailyItem, weatherInfo, index);
  const dateText = formatWeatherDate(dailyItem) || fallbackWeatherDate(index);
  const shortDateText = shortWeatherDate(dateText, index);
  const clothingTip = buildClothingTip(label, dailyItem, weatherInfo, index);
  return { label, temperatureText, dateText, shortDateText, clothingTip, preview: !fromDay && !fromMetadata, ...weatherOptions[label] };
}

function normalizePoiForImageRequest(poi, fallbackId, fallbackDescription = "") {
  if (!poi) return null;

  const duration = Number(poi.duration_minutes);
  const lat = Number(poi.lat);
  const lng = Number(poi.lng);
  return {
    id: poi.id || fallbackId,
    name: poi.name || "推荐景点",
    name_en: poi.name_en || null,
    district: poi.district || "推荐区域",
    type: poi.type || "attraction",
    category: poi.category || "旅行推荐",
    description: poi.description || fallbackDescription || `${poi.name || "推荐景点"}旅行点。`,
    tags: Array.isArray(poi.tags) ? poi.tags : [],
    recommended_time: Array.isArray(poi.recommended_time) ? poi.recommended_time : [],
    duration_minutes: Number.isFinite(duration) ? duration : 90,
    indoor: Boolean(poi.indoor),
    budget_level: poi.budget_level || "medium",
    lat: Number.isFinite(lat) ? lat : null,
    lng: Number.isFinite(lng) ? lng : null,
  };
}

function normalizeDayForImageRequest(day) {
  return {
    ...day,
    slots: (day.slots || []).map((slot, index) => ({
      ...slot,
      poi: normalizePoiForImageRequest(slot.poi, `day-${day.day}-${index}`, slot.description),
    })),
  };
}

function collectMatchedPoisForImageRequest(days, matchedPois = []) {
  const pois = [
    ...matchedPois.map((poi, index) => normalizePoiForImageRequest(poi, `matched-${index}`, poi?.description)),
    ...days.flatMap((day) => (day.slots || []).map((slot) => slot.poi).filter(Boolean)),
  ].filter(Boolean);

  const seen = new Set();
  return pois.filter((poi) => {
    const key = poi.id || poi.name;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function getImageScopeData(plan, scope, dayNumber) {
  const day = plan.days.find((item) => item.day === Number(dayNumber)) || plan.days[0];
  if (scope === "day" && day) {
    const requestDay = normalizeDayForImageRequest(day);
    const matchedPois = collectMatchedPoisForImageRequest([requestDay]);

    return {
      label: `Day ${day.day} 单天图`,
      days: [day],
      itinerary: {
        ...plan,
        summary: `${plan.destination} Day ${day.day} 单日行程图，突出当天路线、天气、餐饮和重点景点。`,
        days: [requestDay],
        matched_pois: matchedPois,
        metadata: {
          ...(plan.metadata || {}),
          image_scope: "single_day",
          image_day: day.day,
          original_days: plan.days.length,
        },
      },
    };
  }

  const requestDays = (plan.days || []).map(normalizeDayForImageRequest);
  return {
    label: `${plan.days.length} 日全程图`,
    days: plan.days,
    itinerary: {
      ...plan,
      days: requestDays,
      matched_pois: collectMatchedPoisForImageRequest(requestDays, plan.matched_pois || []),
      metadata: {
        ...(plan.metadata || {}),
        image_scope: "full_trip",
        original_days: plan.days.length,
      },
    },
  };
}

function renderInlineBold(text, lineKey) {
  return String(text)
    .split(/(\*\*[^*]+\*\*)/g)
    .filter(Boolean)
    .map((part, index) => {
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={`${lineKey}-${index}`}>{part.slice(2, -2)}</strong>;
      }
      return <span key={`${lineKey}-${index}`}>{part}</span>;
    });
}

function renderRouteHint(text) {
  return String(text)
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, index) => (
      <span className="hint-line" key={`${line}-${index}`}>
        {renderInlineBold(line, `hint-${index}`)}
      </span>
    ));
}

function isPosterUpdateRequest(text) {
  const normalized = text.trim();
  const imageWords = ["海报", "图片", "右侧图", "AI 行程图", "AI行程图"];
  const actionWords = ["更新", "重新生成", "重生成", "生成", "刷新", "改一下"];
  return imageWords.some((word) => normalized.includes(word)) && actionWords.some((word) => normalized.includes(word));
}

function isItineraryTableUpdateRequest(text) {
  const normalized = text.trim();
  const tableWords = ["行程表", "行程图", "形成图", "行程", "路线", "计划"];
  const actionWords = ["更新", "修改", "重新规划", "重排", "调整", "刷新", "改一下"];
  return tableWords.some((word) => normalized.includes(word)) && actionWords.some((word) => normalized.includes(word));
}

function getStyleMeta(style) {
  const match = styleIconMap.find((item) => item.keys.some((key) => style.includes(key)));
  return match || { icon: Sparkles, tone: "blue" };
}

function App() {
  const [form, setForm] = useState({
    destination: "",
    days: 3,
    budget: "medium",
    interests: ["历史", "美食", "夜景"],
    pace: "balanced",
    notes: "请输入您的想法~",
  });
  const [plan, setPlan] = useState(demoPlan);
  const [activeDay, setActiveDay] = useState(1);
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState("");
  const [generatedImageUrl, setGeneratedImageUrl] = useState("");
  const [generatedImageBase64, setGeneratedImageBase64] = useState("");
  const [imageLoading, setImageLoading] = useState(false);
  const [imageError, setImageError] = useState("");
  const [imageScope, setImageScope] = useState("trip");
  const [imageDayNumber, setImageDayNumber] = useState(1);
  const [formError, setFormError] = useState("");
  const [hasGeneratedPlan, setHasGeneratedPlan] = useState(false);
  const styleOptions = fallbackStyleOptions;
  const [chatMessages, setChatMessages] = useState([
    { role: "ai", text: "我是你的旅行助手。路上遇到下雨、太累、想换餐厅、不知道路都可以直接问我。", time: "Ready" },
  ]);
  const [chatInput, setChatInput] = useState("");
  const [pendingAdjustment, setPendingAdjustment] = useState("");
  const [pendingAdjustmentDay, setPendingAdjustmentDay] = useState(null);

  const currentPlan = normalizePlan(plan);
  const aiPolish = currentPlan.metadata?.ai_polish || {};
  const selectedDay = currentPlan.days.find((day) => day.day === activeDay) || currentPlan.days[0];
  const imageScopeData = getImageScopeData(currentPlan, imageScope, imageDayNumber);
  const imagePreviewDays = imageScopeData.days;
  const imageRouteStops = imagePreviewDays
    .flatMap((day) => day.slots.map((slot) => slot.poi?.name).filter(Boolean))
    .slice(0, 6);
  const generatedImageSrc = generatedImageUrl || (generatedImageBase64 ? `data:image/jpeg;base64,${generatedImageBase64}` : "");
  const totalMinutes = selectedDay?.total_duration_minutes || 0;
  const selectedDayTimeRanges = buildDayTimeRanges(selectedDay?.slots || []);
  const selectedDayIndex = selectedDay
    ? Math.max(
        0,
        currentPlan.days.findIndex((day) => day.day === selectedDay.day)
      )
    : 0;
  const selectedDayWeather = selectedDay ? getDayWeather(selectedDay, selectedDayIndex, currentPlan) : null;
  const selectedDayNote = selectedDay
    ? aiPolish.day_notes?.find((item) => item.day === selectedDay.day)
    : null;
  const SelectedWeatherIcon = selectedDayWeather?.icon || CloudSun;
  const destinationMark = (currentPlan.destination || "AI").slice(0, 2).toUpperCase();
  const routeStops = currentPlan.days
    .flatMap((day) => day.slots.map((slot) => slot.poi?.name).filter(Boolean))
    .slice(0, Math.max(7, currentPlan.days.length));
  const selectedBudgetOption = budgetOptions.find((item) => item.value === form.budget) || budgetOptions[1];
  const BudgetIcon = selectedBudgetOption.icon;
  const budgetStrategy = currentPlan.metadata?.budget_strategy;
  const activeBudgetStrategy = budgetStrategy?.level === form.budget ? budgetStrategy : null;
  const isInitialView = !hasGeneratedPlan;

  const resetGeneratedImage = () => {
    setGeneratedImageUrl("");
    setGeneratedImageBase64("");
    setImageError("");
  };

  const updateField = (key, value) => {
    if (key === "destination" && String(value).trim()) {
      setFormError("");
    }
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const toggleInterest = (interest) => {
    setForm((prev) => {
      const exists = prev.interests.includes(interest);
      const interests = exists ? prev.interests.filter((item) => item !== interest) : [...prev.interests, interest];
      return { ...prev, interests };
    });
  };

  const handleGenerate = async () => {
    if (!form.destination.trim()) {
      setFormError("请先输入目的地");
      return;
    }

    const payload = buildPayload(form);
    setFormError("");
    setLoadingMessage("正在生成个性化行程...");
    setLoading(true);
    resetGeneratedImage();
    try {
      const result = await createTravelPlan(payload);
      const nextPlan = normalizePlan(result);
      setPlan(nextPlan);
      setHasGeneratedPlan(true);
      setActiveDay(1);
      setImageDayNumber(1);
      setPendingAdjustment("");
      setPendingAdjustmentDay(null);
    } catch (error) {
      const fallback = buildDemoPlan(payload);
      setPlan(fallback);
      setHasGeneratedPlan(true);
      setActiveDay(1);
      setImageDayNumber(1);
      setPendingAdjustment("");
      setPendingAdjustmentDay(null);
      resetGeneratedImage();
    } finally {
      setLoading(false);
      setLoadingMessage("");
    }
  };

  const applyPendingAdjustment = async (feedback, adjustmentDay, successText) => {
    const adjustmentText = feedback.trim();
    if (!adjustmentText) return false;

    setLoadingMessage("正在重新规划行程表...");
    setLoading(true);
    resetGeneratedImage();
    try {
      const targetActiveDay = adjustmentDay || activeDay;
      const adjusted = await adjustTravelPlan(currentPlan, adjustmentText, form.budget, targetActiveDay);
      const nextPlan = normalizePlan(adjusted);
      setPlan(nextPlan);
      setActiveDay(nextPlan.days.some((day) => day.day === targetActiveDay) ? targetActiveDay : nextPlan.days[0]?.day || 1);
      setImageDayNumber(1);
      setPendingAdjustment("");
      setPendingAdjustmentDay(null);
      setChatMessages((prev) => [
        ...prev,
        { role: "ai", text: successText || "已按你刚才的调整需求更新中间行程表。", time: "现在" },
      ]);
      return true;
    } catch (error) {
      setChatMessages((prev) => [
        ...prev,
        { role: "ai", text: "这次行程表更新没有成功，请换一种更明确的说法，例如：把建大美食街移到明天晚上。", time: "现在" },
      ]);
      return false;
    } finally {
      setLoading(false);
      setLoadingMessage("");
    }
  };

  const handleChatSend = async () => {
    const feedback = chatInput.trim();
    if (!feedback) return;

    const userMessage = { role: "user", text: feedback, time: "现在" };
    setChatMessages((prev) => [...prev, userMessage]);
    setChatInput("");

    if (isPosterUpdateRequest(feedback)) {
      await generatePosterImage();
      setChatMessages((prev) => [
        ...prev,
        { role: "ai", text: `已更新右侧${imageScopeData.label}。`, time: "现在" },
      ]);
      return;
    }

    if (isItineraryTableUpdateRequest(feedback)) {
      if (pendingAdjustment.trim()) {
        await applyPendingAdjustment(
          pendingAdjustment,
          pendingAdjustmentDay || activeDay,
          "已把刚才的调整应用到中间行程表。"
        );
      } else {
        setChatMessages((prev) => [
          ...prev,
          { role: "ai", text: "可以更新中间行程表。请先告诉我要调整哪个景点，比如：把建大美食街移到明天晚上。", time: "现在" },
        ]);
      }
      return;
    }

    setPendingAdjustment(feedback);
    setPendingAdjustmentDay(activeDay);

    try {
      const response = await askTravelAssistant(currentPlan, feedback, chatMessages, form.budget);
      if (response.adjusted_itinerary) {
        setPlan(response.adjusted_itinerary);
        setPendingAdjustment("");
        setPendingAdjustmentDay(null);
      }
      setChatMessages((prev) => [...prev, { role: "ai", text: response.reply, time: "现在" }]);
    } catch (error) {
      try {
        const adjusted = await adjustTravelPlan(currentPlan, feedback, form.budget, activeDay);
        setPlan(adjusted);
        setPendingAdjustment("");
        setPendingAdjustmentDay(null);
        setChatMessages((prev) => [
          ...prev,
          { role: "ai", text: "旅行助手暂时不可用，已先根据本地规则调整行程。", time: "现在" },
        ]);
      } catch (fallbackError) {
        setChatMessages((prev) => [
          ...prev,
          { role: "ai", text: "当前服务暂时未连接，已记录你的调整需求，可稍后继续执行。", time: "现在" },
        ]);
      }
    }
  };

  const handleReplan = async () => {
    const feedback = pendingAdjustment.trim();
    if (!feedback) {
      await handleGenerate();
      return;
    }

    await applyPendingAdjustment(feedback, pendingAdjustmentDay || activeDay, "已按你刚才的调整需求重新规划行程表。");
  };

  const generatePosterImage = async () => {
    const scopedImageData = getImageScopeData(currentPlan, imageScope, imageDayNumber);
    setImageLoading(true);
    setImageError("");
    setGeneratedImageUrl("");
    setGeneratedImageBase64("");

    try {
      const result = await generateImage(
        scopedImageData.itinerary,
        "Travel Poster",
        "1024x1792",
        imageScope,
        imageScope === "day" ? imageDayNumber : null
      );
      if (result.image_url || result.image_base64) {
        setGeneratedImageUrl(result.image_url || "");
        setGeneratedImageBase64(result.image_base64 || "");
      } else {
        setImageError(result.message || "图片生成失败，请稍后再试。");
      }
    } catch (error) {
      setImageError("图片生成失败，请稍后再试。");
    } finally {
      setImageLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-icon">
            <Plane size={22} />
          </span>
          <div>
            <span>AI旅行助手</span>
            <small>智能行程规划与旅行海报生成</small>
          </div>
        </div>
        <div className="topbar-status">
          <span className="nav-chip">
            <Compass size={16} />
            <span>{isInitialView ? form.destination.trim() || "请输入" : currentPlan.destination}</span>
          </span>
        </div>
      </header>

      {loading && (
        <div className="generation-status" role="status" aria-live="polite">
          <span className="generation-status-icon">
            <Loader2 className="spin" size={22} />
          </span>
          <div className="generation-status-copy">
            <strong>{loadingMessage || "正在处理行程..."}</strong>
            <span>检索地点库、查询天气、调用旅行助手润色行程并生成路线建议，完成后自动刷新行程表。</span>
          </div>
          <div className="generation-steps" aria-hidden="true">
            <span>地点库</span>
            <span>天气</span>
            <span>路线</span>
          </div>
          <i />
        </div>
      )}

      <main className="workspace">
        <aside className="left-rail">
          <section className="panel request-panel">
            <div className="panel-heading">
              <h2>旅行需求</h2>
            </div>
            <div className="boarding-strip">
              <span>{form.destination.trim() || "请输入"}</span>
              <b>{form.days}D</b>
            </div>
            <div className="form-grid">
              <label className="field">
                <span>目的地</span>
                <input
                  value={form.destination}
                  onChange={(event) => updateField("destination", event.target.value)}
                  placeholder="请输入目的地"
                />
              </label>
              <label className="field">
                <span>出行天数</span>
                <select value={form.days} onChange={(event) => updateField("days", event.target.value)}>
                  {[1, 2, 3, 4, 5, 6, 7].map((day) => (
                    <option key={day} value={day}>
                      {day} 天
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {formError && <div className="form-alert">{formError}</div>}

            <div className="control-group">
              <div className="group-title">预算</div>
              <div className="option-card-grid">
                {budgetOptions.map((option) => {
                  const Icon = option.icon;
                  return (
                  <button
                    key={option.value}
                    className={form.budget === option.value ? `motion-chip selected ${option.tone}` : `motion-chip ${option.tone}`}
                    type="button"
                    onClick={() => updateField("budget", option.value)}
                  >
                    <span className="style-icon">
                      <Icon size={16} />
                    </span>
                    <span className="motion-copy">
                      <b>{option.label}</b>
                      <small>{option.caption}</small>
                    </span>
                  </button>
                  );
                })}
              </div>
              <div className={`budget-effect ${selectedBudgetOption.tone}`}>
                <BudgetIcon size={17} />
                <span>{activeBudgetStrategy?.tip || selectedBudgetOption.impact}</span>
              </div>
            </div>

            <div className="control-group">
              <div className="group-title">旅行风格（可多选）</div>
              <div className="style-grid">
                {styleOptions.map((interest) => {
                  const meta = getStyleMeta(interest);
                  const Icon = meta.icon;
                  return (
                  <button
                    key={interest}
                    type="button"
                    className={form.interests.includes(interest) ? `style-chip selected ${meta.tone}` : `style-chip ${meta.tone}`}
                    onClick={() => toggleInterest(interest)}
                  >
                    <span className="style-icon">
                      <Icon size={16} />
                    </span>
                    {interest}
                  </button>
                  );
                })}
              </div>
            </div>

            <div className="control-group">
              <div className="group-title">出行强度</div>
              <div className="option-card-grid">
                {paceOptions.map((option) => {
                  const Icon = option.icon;
                  return (
                  <button
                    key={option.value}
                    type="button"
                    className={form.pace === option.value ? `motion-chip selected ${option.tone}` : `motion-chip ${option.tone}`}
                    onClick={() => updateField("pace", option.value)}
                  >
                    <span className="style-icon">
                      <Icon size={16} />
                    </span>
                    <span className="motion-copy">
                      <b>{option.label}</b>
                      <small>{option.caption}</small>
                    </span>
                  </button>
                  );
                })}
              </div>
            </div>

            <label className="field textarea-field">
              <span>告诉 AI 你的更多想法</span>
              <textarea
                value={form.notes}
                onChange={(event) => updateField("notes", event.target.value)}
                maxLength={200}
                placeholder="例如：想看夜景、喜欢咖啡馆、不要太赶..."
              />
              <small>{form.notes.length}/200</small>
            </label>

            <button className="primary-action" type="button" onClick={handleGenerate} disabled={loading}>
              {loading ? <Loader2 className="spin" size={18} /> : <Sparkles size={18} />}
              {loading ? "正在生成中..." : "生成个性化行程"}
            </button>
          </section>

          <section className="panel chat-panel">
            <div className="panel-heading">
              <span className="panel-kicker">Travel Assistant</span>
              <h2>旅行助手</h2>
            </div>
            <div className="assistant-hero">
              <div className="assistant-orbit">
                <Sparkles size={22} />
              </div>
              <div>
                <strong>旅行小助手</strong>
                <span>我是您的旅行助手，旅途中换路线、找附近地点或处理天气变化都可以直接问我哦~</span>
              </div>
            </div>
            <div className="chat-list">
              {chatMessages.map((message, index) => (
                <div className={`chat-message ${message.role}`} key={`${message.role}-${index}`}>
                  <div className="message-main">
                    <strong>{message.role === "user" ? "你" : "旅行助手"}</strong>
                    <span>{message.text}</span>
                  </div>
                  <time>{message.time}</time>
                </div>
              ))}
            </div>
            <div className="chat-input">
              <input
                value={chatInput}
                onChange={(event) => setChatInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") handleChatSend();
                }}
                placeholder="继续输入你的需求..."
              />
              <button type="button" onClick={handleChatSend} aria-label="发送调整需求">
                <Send size={17} />
              </button>
            </div>
          </section>
        </aside>

        <section className="main-column">
          <section className={isInitialView ? "summary-card starter-summary" : "summary-card"}>
            <div className="city-stamp">
              <span>{isInitialView ? "AI" : destinationMark}</span>
              <small>{isInitialView ? "READY" : `${currentPlan.days.length} DAYS`}</small>
            </div>
            <div className="summary-copy">
              <span className="panel-kicker">{isInitialView ? "Start Planning" : "Generated Route"}</span>
              <h1>
                {isInitialView
                  ? "输入你的偏好，生成一条可执行的旅行路线"
                  : aiPolish.headline || `你的首个 ${currentPlan.days.length} 日个性化旅行计划`}
              </h1>
              <p>
                {isInitialView
                  ? "左侧填写目的地、天数、预算和旅行风格。点击生成后，系统会结合地点库、天气、路线建议和旅行助手生成完整行程。"
                  : currentPlan.summary}
              </p>
              {isInitialView && (
                <div className="starter-highlights">
                  <span>
                    <Layers3 size={15} />
                    首尔/釜山地点库
                  </span>
                  <span>
                    <CloudSun size={15} />
                    天气与穿衣
                  </span>
                  <span>
                    <WandSparkles size={15} />
                    旅行助手
                  </span>
                </div>
              )}
              {!isInitialView && aiPolish.trip_note && aiPolish.trip_note !== currentPlan.summary && (
                <div className="ai-route-note">
                  <WandSparkles size={16} />
                  <span>{aiPolish.trip_note}</span>
                </div>
              )}
            </div>
            <div className="summary-actions">
              <button type="button" className="ghost-button" onClick={isInitialView ? handleGenerate : handleReplan} disabled={loading}>
                {loading ? <Loader2 className="spin" size={16} /> : <RefreshCw size={16} />}
                {loading ? "规划中" : isInitialView ? "生成路线" : "重新规划"}
              </button>
            </div>
            <div className="route-ribbon">
              {isInitialView && (
                <span className="example-chip">
                  <Sparkles size={14} />
                  下方为示例路线预览
                </span>
              )}
              {routeStops.map((stop, index) => (
                <span key={`${stop}-${index}`}>
                  <i>{index + 1}</i>
                  {stop}
                </span>
              ))}
            </div>
          </section>

          <section className="planner-card">
            <div className="day-tabs">
              {currentPlan.days.map((day, index) => {
                const dayWeather = getDayWeather(day, index, currentPlan);
                const WeatherIcon = dayWeather?.icon;
                return (
                  <button
                    key={day.day}
                    type="button"
                    className={activeDay === day.day ? "active" : ""}
                    onClick={() => setActiveDay(day.day)}
                  >
                    <span className="day-tab-main">
                      <span>Day {day.day}</span>
                      {dayWeather.shortDateText && <em>{dayWeather.shortDateText}</em>}
                    </span>
                    {dayWeather && (
                      <span
                        className={`day-weather ${dayWeather.tone}${dayWeather.preview ? " preview" : ""}`}
                        title={
                          dayWeather.preview
                            ? "实时天气接入后将替换为真实天气"
                            : `${dayWeather.dateText ? `${dayWeather.dateText} · ` : ""}天气：${dayWeather.label}${
                                dayWeather.temperatureText ? ` ${dayWeather.temperatureText}` : ""
                              }`
                        }
                      >
                        <WeatherIcon size={14} />
                        {dayWeather.label}
                        {dayWeather.temperatureText && <b>{dayWeather.temperatureText}</b>}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>

            <div className="plan-layout">
              <div className="timeline">
                <div className="day-brief">
                  <div className="day-brief-copy">
                    <span className="panel-kicker">{isInitialView ? "Example Preview" : `Day ${selectedDay?.day}`}</span>
                    <h2>{selectedDay?.title}</h2>
                    {selectedDayWeather && (
                      <div className={`weather-advice ${selectedDayWeather.tone}`}>
                        <span>
                          <SelectedWeatherIcon size={15} />
                          {selectedDayWeather.dateText && <em>{selectedDayWeather.dateText}</em>}
                          {selectedDayWeather.label}
                          {selectedDayWeather.temperatureText && <b>{selectedDayWeather.temperatureText}</b>}
                        </span>
                        <p>
                          <Shirt size={15} />
                          {selectedDayWeather.clothingTip}
                        </p>
                      </div>
                    )}
                    {selectedDayNote?.strategy && (
                      <div className="day-ai-note">
                        <WandSparkles size={15} />
                        <span>{selectedDayNote.strategy}</span>
                      </div>
                    )}
                  </div>
                  <div className="day-stats">
                    <span>
                      <Route size={16} />
                      {selectedDay?.slots.length || 0} stops
                    </span>
                    <span>
                      <Gauge size={16} />
                      {Math.round(totalMinutes / 60)} h
                    </span>
                  </div>
                </div>
                {selectedDay?.slots.map((slot, index) => {
                  const poi = slot.poi || {};
                  const [start, end] = selectedDayTimeRanges[index] || slotTime[slot.label] || ["--:--", "--:--"];
                  const budgetFit = getBudgetFit(poi.budget_level, form.budget);
                  return (
                    <article className="timeline-item" key={`${slot.title}-${index}`}>
                      <div className="time-range">
                        <strong>{start}</strong>
                        <span>{end}</span>
                      </div>
                      <div className="timeline-dot" />
                      <div className="slot-card">
                        <div className="slot-heading">
                          <div>
                            <span className="stop-index">Stop {index + 1}</span>
                            <h3>{poi.name || slot.title}</h3>
                            <p>
                              <MapPin size={14} />
                              {poi.district || "推荐区域"}
                            </p>
                          </div>
                          <div className="tag-row">
                            <span className="tag primary">{poi.category || "推荐"}</span>
                            <span className={poi.indoor ? "tag indoor" : "tag outdoor"}>
                              {poi.indoor ? "室内" : "室外"}
                            </span>
                          </div>
                        </div>
                        <p className="slot-description">{slot.description}</p>
                        {slot.reason && (
                          <div className="selection-reason">
                            <Compass size={15} />
                            <p>{slot.reason}</p>
                          </div>
                        )}
                        {slot.guide && (
                          <div className="poi-guide">
                            <Sparkles size={15} />
                            <p>{slot.guide}</p>
                          </div>
                        )}
                        <div className="slot-meta">
                          <span>建议停留：{slot.duration_minutes} 分钟</span>
                          <span className={`budget-pill ${budgetFit.tone}`}>
                            预算：{budgetText[poi.budget_level] || "中等"} · {budgetFit.label}
                          </span>
                        </div>
                        {slot.transition_hint && (
                          <div className="transfer-hint">
                            <Route size={15} />
                            <div>{renderRouteHint(slot.transition_hint)}</div>
                          </div>
                        )}
                      </div>
                    </article>
                  );
                })}
                <div className="tip-box">
                  <Sparkles size={16} />
                  小贴士：交通路线已根据行程规划生成，实际出行请以实时路况与当地交通信息为准。
                </div>
              </div>

              <aside className="poster-panel">
                <div className="panel-title">
                  <WandSparkles size={20} />
                  <h2>AI 行程图生成</h2>
                </div>
                <div className="image-scope-control">
                  <div className="image-mode-switch" aria-label="选择行程图范围">
                    <button
                      type="button"
                      className={imageScope === "trip" ? "active" : ""}
                      onClick={() => {
                        setImageScope("trip");
                        resetGeneratedImage();
                      }}
                    >
                      全程图
                    </button>
                    <button
                      type="button"
                      className={imageScope === "day" ? "active" : ""}
                      onClick={() => {
                        setImageScope("day");
                        setImageDayNumber(activeDay);
                        resetGeneratedImage();
                      }}
                    >
                      单天图
                    </button>
                  </div>
                  {imageScope === "day" && (
                    <label className="image-day-select">
                      <span>选择天数</span>
                      <select
                        value={imageDayNumber}
                        onChange={(event) => {
                          const nextDay = Number(event.target.value);
                          setImageDayNumber(nextDay);
                          setActiveDay(nextDay);
                          resetGeneratedImage();
                        }}
                      >
                        {currentPlan.days.map((day) => (
                          <option key={day.day} value={day.day}>
                            Day {day.day}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                </div>
                <div className={`poster-placeholder ${generatedImageSrc ? "has-image" : ""}`}>
                  {generatedImageSrc ? (
                    <img className="poster-generated-image" src={generatedImageSrc} alt={`${imageScopeData.label} AI 行程图`} />
                  ) : (
                    <>
                      <div className="poster-preview-header">
                        <span className="poster-preview-icon">
                          {imageLoading ? <Loader2 className="spin" size={22} /> : <WandSparkles size={22} />}
                        </span>
                        <div>
                          <strong>{imageScopeData.label}</strong>
                        </div>
                      </div>
                      <div className="poster-route-preview">
                        {imageRouteStops.slice(0, 5).map((stop, index) => (
                          <span key={`${stop}-poster`}>
                            <b>{index + 1}</b>
                            {stop}
                          </span>
                        ))}
                      </div>
                      <div className="poster-day-list">
                        {imagePreviewDays.map((day) => {
                          const dayIndex = Math.max(
                            0,
                            currentPlan.days.findIndex((item) => item.day === day.day)
                          );
                          const dayWeather = getDayWeather(day, dayIndex, currentPlan);
                          const WeatherIcon = dayWeather.icon;
                          return (
                            <div key={day.day}>
                              <span>
                                <b>Day {day.day}</b>
                                {day.focus_districts?.[0] || "城市探索"}
                              </span>
                              <small className={`poster-weather ${dayWeather.tone}`}>
                                <WeatherIcon size={13} />
                                {dayWeather.label}
                                {dayWeather.temperatureText && <b>{dayWeather.temperatureText}</b>}
                              </small>
                            </div>
                          );
                        })}
                      </div>
                    </>
                  )}
                </div>

                {imageError && <div className="poster-error">{imageError}</div>}

                <div className="poster-actions">
                  <button type="button" className="solid-button" onClick={generatePosterImage} disabled={imageLoading}>
                    {imageLoading ? <Loader2 className="spin" size={15} /> : <WandSparkles size={15} />}
                    {imageLoading ? "生成中..." : generatedImageSrc ? "重新生成" : "生成图片"}
                  </button>
                  {generatedImageSrc ? (
                    <a className="ghost-button poster-download-link" href={generatedImageSrc} target="_blank" rel="noreferrer">
                      <Download size={15} />
                      打开图片
                    </a>
                  ) : (
                    <button type="button" className="ghost-button disabled" disabled>
                      <Download size={15} />
                      打开图片
                    </button>
                  )}
                </div>
              </aside>
            </div>
          </section>
        </section>
      </main>

      <footer className="feature-strip">
        <div>
          <WandSparkles size={22} />
          <strong>智能规划</strong>
          <span>AI 个性化推荐</span>
        </div>
        <div>
          <MessageSquare size={22} />
          <strong>多轮对话</strong>
          <span>随时调整行程</span>
        </div>
        <div>
          <CloudSun size={22} />
          <strong>实时天气</strong>
          <span>动态调整建议</span>
        </div>
        <div>
          <ImageIcon size={22} />
          <strong>精美海报</strong>
          <span>Ai图片生成</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
