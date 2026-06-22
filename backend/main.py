"""
Main Agent - FastAPI Application Entry Point

The main agent is responsible for:
1. Request routing - identifying request types and dispatching to sub-agents
2. Response aggregation - merging results from multiple agents
3. Health monitoring - service status and metrics

Architecture:
- FastAPI framework with CORS support for frontend integration
- Registers sub-agent routers (customer_assist, return_analysis)
- Provides health check and natural language query endpoints
"""
import logging
import sys
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load .env file from project root
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(env_path)

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from models.schemas import HealthResponse, NaturalQueryRequest, NaturalQueryResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("main-agent")

# Service registry for health checks
SERVICES = {
    "order-server": "mcp_servers/order_server.py",
    "return-server": "mcp_servers/return_server.py",
    "knowledge-server": "mcp_servers/knowledge_server.py",
    "user-profile-server": "mcp_servers/user_profile_server.py",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info("=== Main Agent starting up ===")
    logger.info(f"DeepSeek API configured: {bool(os.getenv('DEEPSEEK_API_KEY'))}")
    yield
    logger.info("=== Main Agent shutting down ===")


app = FastAPI(
    title="智能员工工作台 - 多Agent协同系统",
    description="""
    基于 MCP 协议的电商智能客服与退货分析系统。

    架构说明:
    - 主Agent (Main Agent): 请求路由与响应聚合
    - 客服辅助Agent: 根据对话历史、订单信息、知识库生成建议回复
    - 退货分析Agent: 聚类退货原因、检测异常、生成趋势报表
    - MCP Servers: 订单服务、退货服务、知识库服务、用户画像服务
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register sub-agent routers
from routers.customer_assist import router as customer_assist_router
from routers.return_analysis import router as return_analysis_router

app.include_router(customer_assist_router)
app.include_router(return_analysis_router)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint - verifies service availability."""
    service_status = {}
    for name, path in SERVICES.items():
        full_path = os.path.join(os.path.dirname(__file__), path)
        service_status[name] = "available" if os.path.exists(full_path) else "missing"
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        services=service_status,
    )


@app.post("/api/v1/query", response_model=NaturalQueryResponse)
async def natural_query(request: NaturalQueryRequest):
    """
    Natural language query - the main agent identifies intent and routes to the right sub-agent.

    This is the unified entry point for natural language queries.
    The main agent classifies the intent and dispatches accordingly.
    """
    query = request.query.lower()
    import re
    from datetime import datetime, timedelta
    from calendar import monthrange

    # Chinese numeral to digit mapping
    _CN_DIGITS = {
        '零': 0, '一': 1, '二': 2, '三': 3, '四': 4,
        '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
        '两': 2,
    }

    def _parse_num(s: str) -> int:
        """Parse a number string that may contain Chinese numerals."""
        try:
            return int(s)
        except ValueError:
            return _CN_DIGITS.get(s, 1)

    def parse_date_range(text: str) -> tuple:
        """
        Parse Chinese date expressions from natural language query.
        Returns (start_date, end_date) as YYYY-MM-DD strings, or None if no date found.
        """
        now = datetime.now()

        # Pattern 1: "YYYY年M月份" or "YYYY年M月" e.g. "2024年6月份", "2024年6月"
        m = re.search(r'(\d{4})\s*年\s*(\d{1,2})\s*月', text)
        if m:
            year, month = int(m.group(1)), int(m.group(2))
            if 1 <= month <= 12:
                start = f"{year:04d}-{month:02d}-01"
                last_day = monthrange(year, month)[1]
                end = f"{year:04d}-{month:02d}-{last_day:02d}"
                return (start, end)

        # Pattern 2: "YYYY年" e.g. "2024年"
        m = re.search(r'(\d{4})\s*年', text)
        if m:
            year = int(m.group(1))
            return (f"{year:04d}-01-01", f"{year:04d}-12-31")

        # Pattern 3: "YYYY-MM-DD" or "YYYY/MM/DD"
        m = re.search(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', text)
        if m:
            start = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            m2 = re.search(r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', text[m.end():])
            if m2:
                end = f"{m2.group(1)}-{int(m2.group(2)):02d}-{int(m2.group(3)):02d}"
                return (start, end)
            last_day = monthrange(int(m.group(1)), int(m.group(2)))[1]
            end = f"{m.group(1)}-{int(m.group(2)):02d}-{last_day:02d}"
            return (start, end)

        # Pattern 4: "最近N个月" / "近N个月" e.g. "最近3个月", "近一个月"
        m = re.search(r'(?:最近|近|过去|前)\s*(\d+|[一-鿿])\s*个?\s*月', text)
        if m:
            n = _parse_num(m.group(1))
            end_date = now.strftime("%Y-%m-%d")
            start_date = (now - timedelta(days=n * 30)).strftime("%Y-%m-%d")
            return (start_date, end_date)

        # Pattern 5: "上个月"
        if '上个月' in text or '上月' in text:
            first_of_this = now.replace(day=1)
            end_of_last = first_of_this - timedelta(days=1)
            start_of_last = end_of_last.replace(day=1)
            return (start_of_last.strftime("%Y-%m-%d"), end_of_last.strftime("%Y-%m-%d"))

        # Pattern 6: "这个月" / "本月"
        if '这个月' in text or '本月' in text:
            start = now.replace(day=1).strftime("%Y-%m-%d")
            end = now.strftime("%Y-%m-%d")
            return (start, end)

        # Pattern 7: "最近N天" / "近N天" e.g. "最近7天", "近七天"
        m = re.search(r'(?:最近|近|过去|前)\s*(\d+|[一-鿿])\s*天', text)
        if m:
            n = _parse_num(m.group(1))
            end_date = now.strftime("%Y-%m-%d")
            start_date = (now - timedelta(days=n)).strftime("%Y-%m-%d")
            return (start_date, end_date)

        return None

    # === Intent Classification ===
    if any(w in query for w in ["订单", "物流", "快递", "发货"]):
        intent = "order_query"
        query_type = "order"
        # Route to order server
        from agents.customer_assist_agent import MCPClientSession
        backend_dir = os.path.dirname(__file__)
        order_server = os.path.join(backend_dir, "mcp_servers", "order_server.py")

        if "客户" in query or "CUS" in query:
            # Extract customer ID if mentioned
            import re
            ids = re.findall(r'CUS\d+', request.query)
            if ids:
                async with MCPClientSession(order_server) as session:
                    result_data = await session.call_tool("query_customer_orders", {"customer_id": ids[0]})
                    orders = json.loads(result_data.content[0].text) if result_data.content else {}
            else:
                async with MCPClientSession(order_server) as session:
                    result_data = await session.call_tool("list_all_orders", {})
                    orders = json.loads(result_data.content[0].text) if result_data.content else {}
        else:
            async with MCPClientSession(order_server) as session:
                result_data = await session.call_tool("list_all_orders", {})
                orders = json.loads(result_data.content[0].text) if result_data.content else {}

        result = {"data": orders} if isinstance(orders, dict) else {"data": orders}

    elif any(w in query for w in ["退货", "退款", "异常", "分析", "趋势"]):
        intent = "return_analysis"
        query_type = "return"
        # Route to return analysis agent
        from agents.return_analysis_agent import ReturnAnalysisAgent
        agent = ReturnAnalysisAgent()
        # Parse date range from natural language query
        date_range = parse_date_range(request.query)
        if date_range:
            start_date, end_date = date_range
        else:
            # Default: last 3 months
            now = datetime.now()
            end_date = now.strftime("%Y-%m-%d")
            start_date = (now - timedelta(days=90)).strftime("%Y-%m-%d")
        result = await agent.analyze(start_date, end_date)

    elif any(w in query for w in ["客服", "会话", "对话"]):
        intent = "customer_service"
        query_type = "customer_service"
        # Route to customer assist data lookup
        from utils.db import get_conversations
        convs = get_conversations()
        result = {"total_sessions": len(set(c["session_id"] for c in convs)), "recent": convs[-5:]}

    else:
        intent = "general"
        query_type = "mixed"
        result = {"message": f"已收到您的查询: {request.query}。请尝试更具体的查询，如订单查询、退货分析、客服会话等。"}

    return NaturalQueryResponse(
        original_query=request.query,
        interpreted_intent=intent,
        query_type=query_type,
        result=result,
    )


# Fix: ensure json import is available in this module's scope
import json


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    logger.info(f"Starting Main Agent on port {port}")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
