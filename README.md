# 智能员工工作台 — 多 Agent 协同系统

基于 **MCP 协议**（Model Context Protocol）的电商智能客服与退货分析系统，采用多 Agent 架构，为内部员工（客服、售后经理）提供一站式辅助决策工具。

## 系统架构

```
┌──────────────────────────────────────────────────────┐
│                  前端 (React + Vite)                   │
│   客服辅助面板  │  退货分析面板  │  自然语言查询        │
└──────────────────────┬───────────────────────────────┘
                       │ HTTP REST API
┌──────────────────────▼───────────────────────────────┐
│              主 Agent (FastAPI)                       │
│   路由分发 → 意图识别 → 响应聚合                        │
└────┬─────────┬──────────┬──────────┬─────────────────┘
     │         │          │          │
┌────▼──┐ ┌───▼────┐ ┌───▼────┐ ┌──▼─────────┐
│客服辅助 │ │退货分析 │ │知识库   │ │ 用户画像    │
│Agent   │ │Agent   │ │Agent   │ │ Agent      │
│(MCP    │ │(MCP    │ │(MCP    │ │ (MCP       │
│Client) │ │Client) │ │Client) │ │  Client)   │
└────┬──┘ └───┬────┘ └───┬────┘ └──┬─────────┘
     │        │          │         │
┌────▼──┐ ┌──▼────┐ ┌───▼────┐ ┌──▼─────────┐
│订单   │ │退货   │ │知识库   │ │ 用户画像    │
│MCP    │ │MCP    │ │MCP     │ │ MCP        │
│Server │ │Server │ │Server  │ │ Server     │
└───────┘ └───────┘ └────────┘ └────────────┘
```

### 核心组件

| 组件 | 技术栈 | 职责 |
|------|--------|------|
| **主 Agent** | FastAPI | 请求路由、意图识别、响应聚合 |
| **客服辅助 Agent** | MCP Client + LLM | 生成建议回复、情绪分析、动作推荐 |
| **退货分析 Agent** | MCP Client | 聚类分析、异常检测、趋势报表 |
| **订单 MCP Server** | MCP SDK | 订单/物流信息查询 |
| **退货 MCP Server** | MCP SDK | 退货数据查询、聚类、异常检测 |
| **知识库 MCP Server** | MCP SDK | FAQ 搜索、知识检索 |
| **用户画像 MCP Server** | MCP SDK | 脱敏用户信息查询 |
| **前端工作台** | React + Ant Design + ECharts | 可视化交互界面 |

## 快速启动

### 前置要求

- Python 3.10+
- Node.js 20+
- （可选）DeepSeek API Key — 不配置时使用规则引擎降级模式

### 1. 后端启动

```bash
# 安装依赖
pip install -r requirements.txt

# 复制环境变量配置
cp .env.example .env
# 编辑 .env 可配置 DEEPSEEK_API_KEY（可选）

# 启动后端
export PYTHONPATH=backend:$PYTHONPATH
python backend/main.py
```

后端启动后访问:
- API: http://localhost:8000
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health

### 2. 前端启动

```bash
cd frontend
npm install
npm run dev
```

前端启动后访问: http://localhost:5173

### 3. 使用 Docker

```bash
# 一键启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -fcd
```

## API 接口

### 客服辅助

```bash
POST /api/v1/customer-assist
{
  "session_id": "SESS001",
  "customer_message": "手机屏幕有坏点",
  "customer_id": "CUS004",
  "order_id": "ORD20240601004"
}
```

### 退货分析

```bash
POST /api/v1/return-analysis
{
  "start_date": "2024-06-01",
  "end_date": "2024-07-31",
  "group_by": "category"
}
```

### 自然语言查询

```bash
POST /api/v1/query
{
  "query": "查看最近的退货分析情况"
}
```

## 配置说明

| 环境变量 | 说明 | 默认值 |
|----------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | (空，使用规则降级) |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 | `https://api.deepseek.com` |
| `LLM_MODEL` | 模型名称 | `deepseek-chat` |
| `PORT` | 后端端口 | `8000` |

不配置 `DEEPSEEK_API_KEY` 时，系统会自动使用**规则引擎降级模式**，基于关键词匹配生成回复和分析，确保核心功能不受影响。

## 技术栈

- **后端框架**: FastAPI + Uvicorn
- **Agent 协议**: MCP (Model Context Protocol) via `mcp` Python SDK
- **AI 模型**: DeepSeek API (OpenAI 兼容接口)
- **数据层**: CSV 文件存储（生产环境可替换为 PostgreSQL）
- **前端**: React 18 + Vite + Ant Design 5 + ECharts
- **部署**: Docker Compose

## 项目结构

```
ecom-agent-system/
├── README.md
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── requirements.txt
├── backend/
│   ├── main.py                    # FastAPI 主入口
│   ├── routers/                   # API 路由
│   │   ├── customer_assist.py
│   │   └── return_analysis.py
│   ├── agents/                    # 子 Agent (MCP Client)
│   │   ├── customer_assist_agent.py
│   │   └── return_analysis_agent.py
│   ├── mcp_servers/               # MCP Server (工具层)
│   │   ├── order_server.py
│   │   ├── return_server.py
│   │   ├── knowledge_server.py
│   │   └── user_profile_server.py
│   ├── models/
│   │   └── schemas.py
│   ├── utils/
│   │   └── db.py
│   └── data/                      # 模拟数据
│       ├── orders.csv
│       ├── returns.csv
│       ├── conversations.csv
│       └── knowledge.json
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── components/
│   │       ├── CustomerAssistPanel.jsx
│   │       ├── ReturnAnalysisPanel.jsx
│   │       └── NaturalQuery.jsx
│   └── vite.config.js
└── scripts/
    ├── run_mcp_servers.sh
    └── seed_data.py
```
