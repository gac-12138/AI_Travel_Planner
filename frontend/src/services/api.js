import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 150000,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function createTravelPlan(payload) {
  const { data } = await apiClient.post("/api/travel/plan", payload);
  return data;
}

export async function adjustTravelPlan(itinerary, feedback, budgetLevel, activeDay = null) {
  const { data } = await apiClient.post("/api/travel/adjust", {
    itinerary,
    feedback,
    budget_level: budgetLevel || null,
    active_day: activeDay,
  });
  return data;
}

export async function askTravelAssistant(itinerary, message, history = [], budgetLevel = null) {
  const { data } = await apiClient.post("/api/agent/chat", {
    itinerary,
    message,
    history,
    budget_level: budgetLevel,
  });
  return data;
}

export async function buildImagePrompt(itinerary, style = "Travel Poster", scope = "trip", day = null) {
  const { data } = await apiClient.post("/api/images/prompt", {
    itinerary,
    style,
    language: "zh-CN",
    scope,
    day,
  });
  return data;
}

export async function generateImage(itinerary, style = "Travel Poster", size = "1024x1792", scope = "trip", day = null) {
  const { data } = await apiClient.post("/api/images/generate", {
    itinerary,
    style,
    language: "zh-CN",
    size,
    scope,
    day,
  });
  return data;
}

export async function fetchPois(limit = 100) {
  const { data } = await apiClient.get("/api/rag/pois", {
    params: { limit },
  });
  return data;
}

export { API_BASE_URL };
