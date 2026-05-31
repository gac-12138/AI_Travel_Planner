export const demoPlan = {
  destination: "首尔",
  summary: "已基于首尔 RAG 演示数据生成 3 天游玩计划。",
  warnings: [],
  metadata: {
    pace: "balanced",
    budget_level: "medium",
    rag_dataset_city: "首尔",
    weather: {
      available: false,
      message: "天气 API 尚未配置，当前显示演示天气状态。",
    },
  },
  matched_pois: [
    { id: "seoul_001", name: "景福宫" },
    { id: "seoul_002", name: "北村韩屋村" },
    { id: "seoul_004", name: "广藏市场" },
    { id: "seoul_006", name: "南山首尔塔" },
  ],
  days: [
    {
      day: 1,
      title: "Day 1：传统文化 + 美食 + 夜景",
      focus_districts: ["钟路区", "中区", "龙山区"],
      total_duration_minutes: 420,
      slots: [
        {
          label: "morning",
          title: "上午：景福宫",
          description: "首尔代表性宫殿，适合体验韩国传统文化。",
          duration_minutes: 120,
          reason: "匹配历史文化与拍照偏好。",
          transition_hint: "同区或相邻区域优先衔接。",
          poi: {
            name: "景福宫",
            district: "钟路区",
            category: "历史文化",
            tags: ["历史文化", "室外"],
            indoor: false,
            budget_level: "low",
          },
        },
        {
          label: "afternoon",
          title: "下午：北村韩屋村",
          description: "保存完好的韩屋村，漫步其中感受传统韩国的魅力。",
          duration_minutes: 90,
          reason: "适合传统文化路线和街区散步。",
          transition_hint: "建议从景福宫步行或短程公交前往。",
          poi: {
            name: "北村韩屋村",
            district: "钟路区",
            category: "传统街区",
            tags: ["传统街区", "室外"],
            indoor: false,
            budget_level: "low",
          },
        },
        {
          label: "lunch",
          title: "午餐：广藏市场",
          description: "首尔传统市场之一，适合体验韩国街头小吃。",
          duration_minutes: 90,
          reason: "匹配美食体验偏好。",
          transition_hint: "从钟路区可快速衔接。",
          poi: {
            name: "广藏市场",
            district: "钟路区",
            category: "传统市场",
            tags: ["美食体验", "室内"],
            indoor: true,
            budget_level: "low",
          },
        },
        {
          label: "evening",
          title: "晚上：南山首尔塔",
          description: "首尔地标性景点，可以俯瞰整座城市夜景。",
          duration_minutes: 120,
          reason: "匹配夜景和城市观景偏好。",
          transition_hint: "建议傍晚前往，减少等待时间。",
          poi: {
            name: "南山首尔塔",
            district: "龙山区",
            category: "城市观景",
            tags: ["夜景", "室外"],
            indoor: false,
            budget_level: "medium",
          },
        },
      ],
    },
    {
      day: 2,
      title: "Day 2：潮流街区 + 咖啡馆",
      focus_districts: ["麻浦区", "城东区"],
      total_duration_minutes: 390,
      slots: [
        {
          label: "morning",
          title: "上午：首尔森林",
          description: "大型城市公园，适合轻松散步和自然休闲。",
          duration_minutes: 120,
          reason: "降低行程强度，补充自然风景。",
          transition_hint: "可与圣水洞组合。",
          poi: {
            name: "首尔森林",
            district: "城东区",
            category: "自然休闲",
            tags: ["自然风光", "室外"],
            indoor: false,
            budget_level: "low",
          },
        },
        {
          label: "afternoon",
          title: "下午：圣水洞",
          description: "以工业风咖啡馆和潮牌店闻名的热门街区。",
          duration_minutes: 150,
          reason: "匹配咖啡馆、潮流和拍照偏好。",
          transition_hint: "建议步行探索主要街区。",
          poi: {
            name: "圣水洞",
            district: "城东区",
            category: "潮流街区",
            tags: ["咖啡馆", "购物"],
            indoor: false,
            budget_level: "medium",
          },
        },
        {
          label: "evening",
          title: "晚上：弘大步行街",
          description: "街头表演、年轻人文化和夜间餐饮集中。",
          duration_minutes: 120,
          reason: "匹配夜生活和年轻潮流路线。",
          transition_hint: "地铁换乘前往更稳妥。",
          poi: {
            name: "弘大步行街",
            district: "麻浦区",
            category: "年轻人街区",
            tags: ["夜生活", "潮流"],
            indoor: false,
            budget_level: "medium",
          },
        },
      ],
    },
    {
      day: 3,
      title: "Day 3：购物 + 休闲放松",
      focus_districts: ["江南区", "松坡区"],
      total_duration_minutes: 420,
      slots: [
        {
          label: "morning",
          title: "上午：奉恩寺",
          description: "位于江南商圈附近的传统寺庙，氛围安静。",
          duration_minutes: 90,
          reason: "在现代商圈中补充传统文化体验。",
          transition_hint: "可与 COEX 商圈衔接。",
          poi: {
            name: "奉恩寺",
            district: "江南区",
            category: "寺庙文化",
            tags: ["传统", "安静"],
            indoor: false,
            budget_level: "low",
          },
        },
        {
          label: "afternoon",
          title: "下午：COEX Mall",
          description: "大型地下购物中心，适合购物、美食和室内休闲。",
          duration_minutes: 180,
          reason: "匹配购物和雨天备选需求。",
          transition_hint: "步行即可衔接奉恩寺。",
          poi: {
            name: "COEX Mall",
            district: "江南区",
            category: "大型商场",
            tags: ["购物", "室内"],
            indoor: true,
            budget_level: "high",
          },
        },
        {
          label: "evening",
          title: "晚上：乐天世界塔",
          description: "现代城市地标，可欣赏首尔全景。",
          duration_minutes: 120,
          reason: "作为结尾观景点，完成城市印象。",
          transition_hint: "建议错峰前往。",
          poi: {
            name: "乐天世界塔",
            district: "松坡区",
            category: "现代地标",
            tags: ["观景", "室内"],
            indoor: true,
            budget_level: "high",
          },
        },
      ],
    },
  ],
};

const dayTemplates = demoPlan.days;

function cloneDayWithNumber(day, dayNumber) {
  const slots = day.slots.map((slot, slotIndex) => ({
    ...slot,
    title: slot.title,
    poi: {
      ...slot.poi,
    },
    reason: dayNumber <= dayTemplates.length ? slot.reason : `${slot.reason} 作为第 ${dayNumber} 天的演示备选路线。`,
    transition_hint: slot.transition_hint,
    demo_key: `${dayNumber}-${slotIndex}`,
  }));

  return {
    ...day,
    day: dayNumber,
    title:
      dayNumber <= dayTemplates.length
        ? day.title
        : `Day ${dayNumber}：${day.focus_districts.join(" + ")} 延展探索`,
    slots,
  };
}

export function buildDemoPlan(payload) {
  const requestedDays = Number(payload.days || 3);
  const days = Array.from({ length: requestedDays }, (_, index) => {
    const template = dayTemplates[index % dayTemplates.length];
    return cloneDayWithNumber(template, index + 1);
  });

  return {
    ...demoPlan,
    destination: payload.destination || "首尔",
    days,
    summary: `前端演示模式：已为“${payload.destination || "首尔"}”生成 ${days.length} 天游玩计划。`,
    metadata: {
      ...demoPlan.metadata,
      pace: payload.pace,
      budget_level: payload.budget_level,
      requested_destination: payload.destination,
    },
    warnings:
      payload.destination && payload.destination !== "首尔"
        ? [`当前前端演示数据以首尔 RAG 样例为主，已保留目的地“${payload.destination}”。`]
        : [],
  };
}
