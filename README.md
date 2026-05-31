# AI Travel Planner 项目说明

AI Travel Planner 是一个基于 RAG 数据、MiniMax 对话能力、天气 API 和图片生成能力的智能旅行规划演示项目。用户可以输入目的地、天数、预算、旅行风格和补充需求，系统生成结构化多日行程，并支持在旅途中通过旅行助手继续调整路线。

当前项目以前后端分离方式实现：

- 前端：React + Vite + Axios + lucide-react
- 后端：FastAPI + Pydantic + httpx
- RAG 数据：根目录 `json` 文件，本阶段主要是首尔与釜山 POI 演示数据
- 对话模型：MiniMax 文本 API，已用于旅行助手、行程调整解析、景点间路线建议
- 天气能力：UAPI 天气 SDK，已返回天气、温度和穿衣提醒
- 图片生成：MiniMax Image API，已支持竖版全程图/单天图生成

更多项目背景、功能拆解、架构说明和未来展望见 [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)。

## 当前实现状态

已完成：

- 旅行需求表单：目的地、天数、预算、旅行风格、出行强度、补充需求
- RAG 检索：读取根目录 `json`，按标签、类型、区域、预算、室内外等字段打分
- 多日行程生成：支持 1-7 天前端选择，后端模型支持更长天数
- 用户自定义目的地：目的地可自由输入；当前 POI 推荐主要来自首尔与釜山演示数据
- 行程时间轴：按当天站点数量生成不重复时间段
- 景点间交通建议：由 MiniMax 生成“怎么去下一站”的具体文本
- MiniMax 行程润色：生成页面主标题、整条路线说明、每日策略和每个景点的选择理由
- MiniMax 图片生成：后端使用本地固定中文旅行信息图模板，再调用 MiniMax Image API 生成图片
- 旅行助手：接入 MiniMax，可回答旅途中换路线、找餐厅、下雨、太累等问题
- 重新规划：用户提出调整后，可点击重新规划更新中间行程表
- 天气接入：支持晴天、下雨、多云、阴天、下雪五类展示
- 温度展示：顶部、Day Tab、右侧生成面板均可展示温度
- 穿衣提醒：按天气和温度生成每日穿衣/防晒/雨具提醒
- AI 行程图面板：支持全程图/单天图范围选择、竖版 9:16 图片生成和打开图片
- 生成/重新规划状态：页面内显示明显的悬浮进度提示

暂未完成或保留为占位：

- 地图 API 和真实导航耗时：交通建议由 MiniMax 根据已知地点生成，未接入地图路径服务
- 多城市 RAG 数据：当前为了演示只维护了首尔与釜山数据
- 用户账号、保存到云端、分享链接：当前未实现持久化

## 项目结构

```text
AI_Travel_Planner/
├── README.md                 # 运行、配置和接口说明
├── PROJECT_OVERVIEW.md       # 项目说明、总结与未来展望
├── PRD.md                    # 产品需求与当前进度
├── BACKEND_GUIDE.md          # 已合并到 README 的后端说明入口
├── json                      # 首尔/釜山 RAG POI 数据
├── backend/
│   ├── main.py               # FastAPI 入口
│   ├── requirements.txt
│   ├── core/
│   │   └── config.py         # 环境变量与配置
│   ├── models/
│   │   └── travel.py         # Pydantic 数据模型
│   ├── routes/
│   │   ├── health.py
│   │   ├── rag.py
│   │   ├── travel.py
│   │   ├── agent.py
│   │   └── images.py
│   ├── services/
│   │   ├── rag_service.py
│   │   ├── itinerary_service.py
│   │   ├── agent_service.py
│   │   ├── llm_service.py
│   │   ├── weather_service.py
│   │   └── image_service.py
│   └── utils/
│       └── text.py
└── frontend/
    ├── README.md             # 已合并到 README 的前端说明入口
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── mockData.js
        ├── styles.css
        └── services/
            └── api.js
```

## 环境变量

根目录 `.env` 可配置：

```env
RAG_DATA_PATH=json

MINIMAX_API_KEY=
MINIMAX_MODEL=MiniMax-M2.7
MINIMAX_API_BASE=https://api.minimax.chat/v1
MINIMAX_IMAGE_MODEL=image-01
MINIMAX_IMAGE_API_BASE=https://api.minimaxi.com/v1

WEATHER_API_KEY=
WEATHER_API_BASE=https://uapis.cn

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CORS_ORIGIN_REGEX=^(https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?|null)$
```

兼容说明：

- MiniMax 也兼容 `minimax_api_key`、`minimax_api_keys` 写法。
- 天气 API 也兼容 `weather_api_key`、`weather_api_keys` 写法。
- 如果一个变量里填了多个 key，后端会使用逗号前的第一个。
- MiniMax 当前默认使用 `https://api.minimax.chat/v1`。如果换成其他地区 key，再按实际服务地址调整。
- MiniMax 图片接口默认使用 `https://api.minimaxi.com/v1/image_generation`，如果该域名不可用，后端会兼容尝试 `https://api.minimax.io/v1/image_generation`。

## 安装依赖

后端使用根目录 `.venv`：

```powershell
.\.venv\Scripts\python.exe -m ensurepip --upgrade
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

前端依赖：

```powershell
cd frontend
npm.cmd install
```

## 本地启动

先启动后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

再启动前端：

```powershell
cd frontend
npm.cmd run dev
```

默认访问：

```text
前端：http://127.0.0.1:5173
后端文档：http://127.0.0.1:8000/docs
健康检查：http://127.0.0.1:8000/health
```

前端默认请求 `http://127.0.0.1:8000`。如果需要改后端地址：

```powershell
cd frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm.cmd run dev
```

## 同一 WiFi 下其他设备访问

默认 `127.0.0.1` 只能本机访问。如果需要同一 WiFi 的手机或另一台电脑打开：

1. 在 Windows PowerShell 查看本机 WiFi IPv4：

```powershell
ipconfig
```

假设本机 IP 是 `192.168.1.23`。

2. 后端监听所有网卡：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

3. 前端监听所有网卡，并指向局域网后端：

```powershell
cd frontend
$env:VITE_API_BASE_URL="http://192.168.1.23:8000"
npm.cmd run dev -- --host 0.0.0.0 --port 5173
```

4. 另一台设备访问：

```text
http://192.168.1.23:5173
```

如果页面能打开但接口失败，通常是 Windows 防火墙或 CORS。可在 `.env` 中加入：

```env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://192.168.1.23:5173
```

重启后端后再试。此方式只建议在可信局域网内演示。

## 后端接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 查看服务状态、API 配置状态 |
| GET | `/api/rag/pois` | 查看 POI 数据，可按条件过滤 |
| POST | `/api/rag/search` | RAG 检索 |
| POST | `/api/travel/plan` | 生成结构化行程 |
| POST | `/api/travel/adjust` | 根据用户反馈重新规划行程 |
| POST | `/api/agent/chat` | 旅行助手对话，优先调用 MiniMax |
| POST | `/api/images/prompt` | 生成固定中文行程图 Prompt |
| POST | `/api/images/generate` | 调用 MiniMax Image API 生成竖版行程图 |

生成行程请求示例：

```json
{
  "destination": "首尔",
  "days": 3,
  "budget_level": "medium",
  "interests": ["历史", "美食", "夜景"],
  "pace": "balanced",
  "notes": "喜欢咖啡馆和拍照，不想走太多路"
}
```

调整行程请求需要传入完整 `itinerary`：

```json
{
  "itinerary": {},
  "feedback": "今天的建大美食街帮我安排到明天的行程中",
  "budget_level": "medium",
  "active_day": 1
}
```

## 前端功能说明

前端首页就是工作台，不再做营销式落地页。主要区域：

- 左侧旅行需求：配置目的地、天数、预算、旅行风格、出行强度、补充需求
- 左侧旅行助手：旅途中通过 MiniMax 询问问题或提交调整需求
- 中间行程表：按 Day 展示时间轴、景点、预算、交通建议、天气和穿衣提醒
- 右侧 AI 行程图：选择全程图或单天图，生成竖版旅行信息图，并打开图片

旅行风格当前保留：

```text
历史、美食、夜景、购物、咖啡馆、自然、拍照、约会
```

## RAG 数据来源

当前项目的 RAG 数据来自根目录下的 `json` 文件，由项目内手工整理维护，主要用于演示行程规划、检索和推荐流程。

数据说明：

- 覆盖城市：首尔、釜山。
- 数据类型：POI 景点、餐饮、购物、咖啡馆、夜景/夜生活等旅行地点。
- 数据整理方式：基于公开旅游信息、常见旅行攻略信息和城市 POI 常识整理为结构化演示数据。
- 数据文件位置：`json`，可通过 `.env` 中的 `RAG_DATA_PATH=json` 修改读取路径。
- 城市隔离方式：首尔数据使用 `seoul_` ID 前缀，釜山数据使用 `busan_` ID 前缀，后端会根据用户输入目的地筛选对应城市数据。

注意：当前 RAG 数据不是实时联网数据，不保证营业时间、票价、排队情况、交通耗时等信息实时准确。真实上线时建议接入正式 POI 数据源、地图 API 或自建可更新数据库。

## 数据格式

根目录 `json` 是 RAG 数据源，当前包含首尔与釜山 POI。数组中每个 POI 使用如下结构：

```json
{
  "id": "seoul_001",
  "name": "景福宫",
  "name_en": "Gyeongbokgung Palace",
  "district": "钟路区",
  "type": "attraction",
  "category": "历史文化",
  "description": "首尔代表性宫殿，适合体验韩国传统文化。",
  "tags": ["历史", "文化", "拍照", "传统建筑"],
  "recommended_time": ["morning"],
  "duration_minutes": 120,
  "indoor": false,
  "budget_level": "low",
  "lat": 37.5796,
  "lng": 126.977
}
```

重要字段：

- `type`：`attraction`、`restaurant`、`shopping`、`cafe`、`nightlife`
- `recommended_time`：`morning`、`lunch`、`afternoon`、`evening`、`night`
- `budget_level`：`low`、`medium`、`high`
- `lat/lng`：用于路线建议上下文，当前未接入地图 API

## 验证命令

后端语法检查：

```powershell
.\.venv\Scripts\python.exe -m compileall backend
```

前端构建：

```powershell
cd frontend
npm.cmd run build
```

有时 Vite/Rollup 在 Windows 上可能偶发报 `index.html` 绝对路径相关错误；如果代码已完成 transform，通常重新执行一次 `npm.cmd run build` 即可。

## 当前限制与后续方向

当前限制：

- RAG 数据只有首尔和釜山样例，其他目的地只保留展示名，推荐地点仍来自当前样例库。
- 路线建议不是地图服务结果，不能保证真实换乘方向、耗时和票价。
- MiniMax 图片生成可以产出旅行海报，但模型对复杂中文小字仍不稳定，因此当前 Prompt 已限制文字极少。
- 保存行程、分享链接和账号体系暂未实现。

后续建议：

- 增加其他城市 RAG 数据，并按城市隔离检索。
- 接入地图/交通 API，用真实路径替换 MiniMax 推断路线。
- 将图片生成升级为“AI 背景图 + 前端 Canvas/后端 PIL 叠加中文文字”，提升中文可读性。
- 增加行程持久化、分享链接和导出功能。
- 给旅行助手增加更严格的结构化调整能力，例如拖拽移动景点、指定时间段、删除站点。
