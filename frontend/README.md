# 前端说明

前端启动、接口配置、页面功能和联调方式已经统一合并到根目录 [README.md](../README.md)，项目背景和功能说明见 [PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md)。

当前前端是 React + Vite 工作台界面，主要区域包括：

- 左侧旅行需求表单：目的地、天数、预算、风格、强度和补充需求。
- 左侧旅行助手：用于途中问答和自然语言调整。
- 中间行程表：展示 Day Tab、天气日期、穿衣提醒、时间轴、景点攻略和下一站路线。
- 右侧 AI 行程图：支持全程图/单天图，生成竖版 9:16 中文旅行信息图，并打开图片。

常用前端启动命令：

```powershell
npm.cmd install
npm.cmd run dev
```

默认访问地址：

```text
http://127.0.0.1:5173
```

如果需要指定后端地址：

```powershell
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm.cmd run dev
```

构建检查：

```powershell
npm.cmd run build
```
