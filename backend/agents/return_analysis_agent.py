"""
Return Analysis Agent

Uses MCP Client to connect to the return analysis server,
aggregates return data, and performs clustering, anomaly detection, and trend analysis.
"""
import json
import os
import sys
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class MCPClientSession:
    """Simple session to connect to an MCP server via stdio."""

    def __init__(self, server_script_path: str):
        self.server_script_path = server_script_path
        self.session = None
        self.stdio_ctx = None

    async def __aenter__(self):
        from mcp import StdioServerParameters
        from mcp.client.stdio import stdio_client
        from mcp.client.session import ClientSession
        import sys as _sys

        server_params = StdioServerParameters(
            command=_sys.executable,
            args=[self.server_script_path],
        )
        self.stdio_ctx = stdio_client(server_params)
        read_stream, write_stream = await self.stdio_ctx.__aenter__()
        self.session = ClientSession(read_stream, write_stream)
        await self.session.__aenter__()
        await self.session.initialize()
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.__aexit__(exc_type, exc_val, exc_tb)
        if self.stdio_ctx:
            await self.stdio_ctx.__aexit__(exc_type, exc_val, exc_tb)


class ReturnAnalysisAgent:
    """Agent for analyzing return data."""

    def __init__(self):
        backend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mcp_servers")
        self.return_server = os.path.join(backend_dir, "return_server.py")

    async def analyze(self, start_date: str, end_date: str, group_by: str = "category") -> dict:
        """
        Perform comprehensive return analysis.

        Args:
            start_date: Start date YYYY-MM-DD
            end_date: End date YYYY-MM-DD
            group_by: Grouping dimension (category/product_sku)

        Returns:
            dict with total_returns, total_refund_amount, clustering, anomalies, trends
        """
        # 1. Get return records
        returns_data = await self._call_mcp(
            self.return_server, "query_returns_by_date",
            {"start_date": start_date, "end_date": end_date}
        )

        if not returns_data or "returns" not in returns_data:
            return {
                "total_returns": 0,
                "total_refund_amount": 0.0,
                "clustering": [],
                "anomalies": [],
                "trends": [],
            }

        all_returns = returns_data["returns"]
        total_refund = sum(float(r.get("refund_amount", 0)) for r in all_returns)

        # 2. Get clustering analysis
        clustering_data = await self._call_mcp(
            self.return_server, "cluster_return_reasons",
            {"start_date": start_date, "end_date": end_date}
        )
        clusters = clustering_data.get("clusters", []) if clustering_data else []

        # 3. Get anomaly detection
        anomaly_data = await self._call_mcp(
            self.return_server, "detect_anomalies",
            {"start_date": start_date, "end_date": end_date}
        )
        anomalies = anomaly_data.get("anomalies", []) if anomaly_data else []

        # 4. Get trend data
        trend_data = await self._call_mcp(
            self.return_server, "return_trend",
            {"start_date": start_date, "end_date": end_date}
        )
        trends = trend_data.get("trends", []) if trend_data else []

        return {
            "total_returns": len(all_returns),
            "total_refund_amount": round(total_refund, 2),
            "clustering": clusters,
            "anomalies": anomalies,
            "trends": trends,
        }

    async def _call_mcp(self, server_path: str, tool_name: str, arguments: dict) -> Optional[dict]:
        """Call an MCP server tool and return parsed result."""
        try:
            async with MCPClientSession(server_path) as session:
                result = await session.call_tool(tool_name, arguments)
                if result.content and len(result.content) > 0:
                    return json.loads(result.content[0].text)
        except Exception as e:
            logger.error(f"MCP call failed: {server_path}/{tool_name}: {e}")
        return None
