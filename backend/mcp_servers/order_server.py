"""
MCP Server: Order Service

Provides order query tools for the MCP ecosystem.
Implements the Model Context Protocol (MCP) using the official Python SDK.
"""
import sys
import os
import asyncio
import json

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from mcp.server.models import InitializationOptions
from mcp.types import ServerCapabilities, ToolsCapability

from utils.db import get_orders, get_order_by_id, get_orders_by_customer

server = Server("order-server", version="1.0.0")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Register available order query tools."""
    return [
        Tool(
            name="query_order",
            description="根据订单号查询订单详细信息，包括订单状态、金额、商品、物流信息等",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "订单号，如 ORD20240601001",
                    }
                },
                "required": ["order_id"],
            },
        ),
        Tool(
            name="query_customer_orders",
            description="查询某个客户的所有订单列表",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "客户ID，如 CUS001",
                    }
                },
                "required": ["customer_id"],
            },
        ),
        Tool(
            name="list_all_orders",
            description="获取所有订单列表（支持按状态筛选）",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "订单状态筛选: delivered/shipped/returning/returned/cancelled，不传则返回全部",
                    }
                },
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool execution requests."""
    if name == "query_order":
        order_id = arguments["order_id"]
        order = get_order_by_id(order_id)
        if order:
            return [TextContent(type="text", text=json.dumps(order, ensure_ascii=False, indent=2))]
        else:
            return [TextContent(type="text", text=f"未找到订单: {order_id}")]

    elif name == "query_customer_orders":
        customer_id = arguments["customer_id"]
        orders = get_orders_by_customer(customer_id)
        return [TextContent(
            type="text",
            text=json.dumps({
                "customer_id": customer_id,
                "total_orders": len(orders),
                "orders": orders
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "list_all_orders":
        status = arguments.get("status")
        orders = get_orders()
        if status:
            orders = [o for o in orders if o["status"] == status]
        return [TextContent(
            type="text",
            text=json.dumps({
                "total": len(orders),
                "orders": orders
            }, ensure_ascii=False, indent=2)
        )]

    raise ValueError(f"Unknown tool: {name}")


async def main():
    """Run the MCP server with stdio transport."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="order-server",
                server_version="1.0.0",
                capabilities=ServerCapabilities(tools=ToolsCapability(listChanged=False)),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
