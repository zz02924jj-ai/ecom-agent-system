"""
MCP Server: User Profile Service

Provides user profile query tools with desensitized data.
Implements the MCP protocol using the official Python SDK.
"""
import sys
import os
import asyncio
import json

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ServerCapabilities, ToolsCapability
from mcp.server.models import InitializationOptions

from utils.db import get_user_profile, get_orders_by_customer, get_returns
from utils.db import get_conversation_by_session

server = Server("user-profile-server", version="1.0.0")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Register available user profile tools."""
    return [
        Tool(
            name="get_customer_profile",
            description="获取客户画像摘要，包括订单数、退货数、退货率等信息（脱敏数据）",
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
            name="get_customer_order_history",
            description="获取客户的历史订单信息（脱敏显示）",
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
            name="get_customer_return_history",
            description="获取客户的退货历史记录",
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
            name="get_session_conversations",
            description="查询客服会话的完整对话记录",
            inputSchema={
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "string",
                        "description": "客服会话ID，如 SESS001",
                    }
                },
                "required": ["session_id"],
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool execution requests."""
    if name == "get_customer_profile":
        customer_id = arguments["customer_id"]
        profile = get_user_profile(customer_id)
        return [TextContent(
            type="text",
            text=json.dumps({
                "customer_id": customer_id,
                "total_orders": profile["total_orders"],
                "total_returns": profile["total_returns"],
                "return_rate": f"{profile['return_rate']:.1%}",
                "total_return_amount": f"¥{profile['total_return_amount']:.2f}",
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "get_customer_order_history":
        customer_id = arguments["customer_id"]
        orders = get_orders_by_customer(customer_id)
        # Desensitize: mask name
        desensitized = []
        for o in orders:
            o_copy = dict(o)
            if len(o_copy.get("customer_name", "")) > 1:
                o_copy["customer_name"] = o_copy["customer_name"][0] + "**"
            # Mask part of address
            addr = o_copy.get("shipping_address", "")
            if len(addr) > 6:
                o_copy["shipping_address"] = addr[:6] + "****"
            desensitized.append(o_copy)
        return [TextContent(
            type="text",
            text=json.dumps({
                "customer_id": customer_id,
                "total_orders": len(desensitized),
                "orders": desensitized,
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "get_customer_return_history":
        customer_id = arguments["customer_id"]
        returns = get_returns()
        customer_returns = [r for r in returns if r["customer_id"] == customer_id]
        return [TextContent(
            type="text",
            text=json.dumps({
                "customer_id": customer_id,
                "total_returns": len(customer_returns),
                "returns": customer_returns,
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "get_session_conversations":
        session_id = arguments["session_id"]
        convs = get_conversation_by_session(session_id)
        return [TextContent(
            type="text",
            text=json.dumps({
                "session_id": session_id,
                "total_messages": len(convs),
                "messages": convs,
            }, ensure_ascii=False, indent=2)
        )]

    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="user-profile-server",
                server_version="1.0.0",
                capabilities=ServerCapabilities(tools=ToolsCapability(listChanged=False)),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
