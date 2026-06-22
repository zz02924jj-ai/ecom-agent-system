"""
MCP Server: Knowledge Base Service

Provides knowledge base retrieval tools including FAQ matching and vector search.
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

from utils.db import get_knowledge_base, search_knowledge

server = Server("knowledge-server", version="1.0.0")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """Register available knowledge base tools."""
    return [
        Tool(
            name="search_faq",
            description="搜索FAQ知识库，匹配最相关的问题和答案。支持输入自然语言问题或关键词。",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词或问题描述",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "返回结果数量，默认5个",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="get_all_faqs",
            description="获取全部FAQ列表，可按分类筛选",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "分类筛选: 退货政策/退款流程/换货流程/物流问题/售后政策/内部流程",
                    }
                },
            },
        ),
        Tool(
            name="get_knowledge_categories",
            description="获取知识库的所有分类列表",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool execution requests."""
    if name == "search_faq":
        query = arguments["query"]
        top_k = arguments.get("top_k", 5)
        results = search_knowledge(query, top_k)
        return [TextContent(
            type="text",
            text=json.dumps({
                "query": query,
                "total_results": len(results),
                "results": [
                    {
                        "id": r["id"],
                        "question": r["question"],
                        "answer": r["answer"],
                        "category": r.get("category", ""),
                        "keywords": r.get("keywords", []),
                    }
                    for r in results
                ],
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "get_all_faqs":
        category = arguments.get("category")
        kb = get_knowledge_base()
        if category:
            kb = [r for r in kb if r.get("category") == category]
        return [TextContent(
            type="text",
            text=json.dumps({
                "total": len(kb),
                "faqs": kb,
            }, ensure_ascii=False, indent=2)
        )]

    elif name == "get_knowledge_categories":
        kb = get_knowledge_base()
        categories = list(set(r.get("category", "未分类") for r in kb))
        return [TextContent(
            type="text",
            text=json.dumps({"categories": sorted(categories)})
        )]

    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="knowledge-server",
                server_version="1.0.0",
                capabilities=ServerCapabilities(tools=ToolsCapability(listChanged=False)),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
