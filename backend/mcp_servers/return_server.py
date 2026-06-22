"""
MCP Server: Return Service

Provides return order and analysis tools.
Implements the MCP protocol using the official Python SDK.
"""
import sys
import os
import asyncio
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ServerCapabilities, ToolsCapability
from mcp.server.models import InitializationOptions

from utils.db import get_returns, get_returns_by_date_range

server = Server("return-server", version="1.0.0")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Register available return analysis tools."""
    return [
        Tool(
            name="query_return_detail",
            description="查询退货单详情",
            inputSchema={
                "type": "object",
                "properties": {
                    "return_id": {
                        "type": "string",
                        "description": "退货单ID，如 R001",
                    }
                },
                "required": ["return_id"],
            },
        ),
        Tool(
            name="query_returns_by_date",
            description="按日期范围查询退货记录",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 YYYY-MM-DD",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYY-MM-DD",
                    },
                },
                "required": ["start_date", "end_date"],
            },
        ),
        Tool(
            name="cluster_return_reasons",
            description="对退货原因进行聚类分析，返回各聚类类别的统计结果",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 YYYY-MM-DD",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYY-MM-DD",
                    },
                },
                "required": ["start_date", "end_date"],
            },
        ),
        Tool(
            name="detect_anomalies",
            description="检测退货异常，如高频退货、异常退款金额等",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 YYYY-MM-DD",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYY-MM-DD",
                    },
                },
                "required": ["start_date", "end_date"],
            },
        ),
        Tool(
            name="return_trend",
            description="获取退货趋势数据，按日期统计退货数量和退款金额",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 YYYY-MM-DD",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYY-MM-DD",
                    },
                },
                "required": ["start_date", "end_date"],
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool execution requests."""
    if name == "query_return_detail":
        return_id = arguments["return_id"]
        returns = get_returns()
        for r in returns:
            if r["return_id"] == return_id:
                return [TextContent(type="text", text=json.dumps(r, ensure_ascii=False, indent=2))]
        return [TextContent(type="text", text=f"未找到退货单: {return_id}")]

    elif name == "query_returns_by_date":
        start = arguments["start_date"]
        end = arguments["end_date"]
        records = get_returns_by_date_range(start, end)
        return [TextContent(
            type="text",
            text=json.dumps({
                "start_date": start,
                "end_date": end,
                "total": len(records),
                "returns": records
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "cluster_return_reasons":
        start = arguments["start_date"]
        end = arguments["end_date"]
        records = get_returns_by_date_range(start, end)

        # Group by return_category
        category_counts = Counter(r.get("return_category", "未分类") for r in records)
        category_refund = defaultdict(float)
        for r in records:
            cat = r.get("return_category", "未分类")
            category_refund[cat] += float(r.get("refund_amount", 0))

        clusters = []
        for cat, count in category_counts.most_common():
            reasons = [
                r["return_reason_text"]
                for r in records
                if r.get("return_category", "未分类") == cat
            ]
            clusters.append({
                "cluster_name": cat,
                "count": count,
                "percentage": round(count / len(records) * 100, 1) if records else 0,
                "top_reasons": reasons[:3],
                "avg_refund_amount": round(category_refund[cat] / count, 2) if count else 0,
            })

        return [TextContent(
            type="text",
            text=json.dumps({
                "total_returns": len(records),
                "clusters": clusters,
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "detect_anomalies":
        start = arguments["start_date"]
        end = arguments["end_date"]
        records = get_returns_by_date_range(start, end)

        anomalies = []

        # 1. High refund amount anomalies
        for r in records:
            refund = float(r.get("refund_amount", 0))
            if refund > 3000:
                anomalies.append({
                    "return_id": r["return_id"],
                    "order_id": r["order_id"],
                    "reason_text": r["return_reason_text"],
                    "anomaly_type": "high_refund",
                    "severity": "high",
                    "description": f"高额退款: ¥{refund:.2f} - {r['return_reason_text']}",
                })

        # 2. Repeated returns by same customer
        customer_counts = Counter(r["customer_id"] for r in records)
        repeated_customers = {c: n for c, n in customer_counts.items() if n >= 2}
        if repeated_customers:
            for cid, cnt in repeated_customers.items():
                customer_returns = [r for r in records if r["customer_id"] == cid]
                for r in customer_returns:
                    anomalies.append({
                        "return_id": r["return_id"],
                        "order_id": r["order_id"],
                        "reason_text": r["return_reason_text"],
                        "anomaly_type": "repeated_return",
                        "severity": "medium",
                        "description": f"客户 {cid} 在期间内退货 {cnt} 次 - {r['return_reason_text']}",
                    })

        # Deduplicate by return_id
        seen = set()
        unique_anomalies = []
        for a in anomalies:
            if a["return_id"] not in seen:
                seen.add(a["return_id"])
                unique_anomalies.append(a)

        return [TextContent(
            type="text",
            text=json.dumps({
                "total_anomalies": len(unique_anomalies),
                "anomalies": unique_anomalies,
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "return_trend":
        start = arguments["start_date"]
        end = arguments["end_date"]
        records = get_returns_by_date_range(start, end)

        # Group by date
        date_stats = defaultdict(lambda: {"count": 0, "refund": 0.0})
        for r in records:
            date_key = r["return_date"][:10]
            date_stats[date_key]["count"] += 1
            date_stats[date_key]["refund"] += float(r.get("refund_amount", 0))

        # Fill in date range
        trends = []
        current = datetime.strptime(start, "%Y-%m-%d")
        end_date = datetime.strptime(end, "%Y-%m-%d")
        while current <= end_date:
            key = current.strftime("%Y-%m-%d")
            stats = date_stats.get(key, {"count": 0, "refund": 0.0})
            trends.append({
                "date": key,
                "return_count": stats["count"],
                "total_refund_amount": round(stats["refund"], 2),
            })
            current += timedelta(days=1)

        return [TextContent(
            type="text",
            text=json.dumps({
                "start_date": start,
                "end_date": end,
                "trends": trends,
            }, ensure_ascii=False, indent=2)
        )]

    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="return-server",
                server_version="1.0.0",
                capabilities=ServerCapabilities(tools=ToolsCapability(listChanged=False)),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
