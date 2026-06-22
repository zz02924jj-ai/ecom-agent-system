#!/bin/bash
# Start all MCP Servers
# Each server runs as a subprocess via stdio transport
# managed by the main FastAPI application.
#
# Usage:
#   ./scripts/run_mcp_servers.sh          # Start backend with all MCP servers
#   ./scripts/run_mcp_servers.sh --check  # Check if all servers are available

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR" || exit 1

check_server() {
    local name=$1
    local path=$2
    if [ -f "$path" ]; then
        echo "✅ $name: $path"
        return 0
    else
        echo "❌ $name: NOT FOUND at $path"
        return 1
    fi
}

if [ "$1" = "--check" ]; then
    echo "=== MCP Server Availability Check ==="
    check_server "order-server"        "backend/mcp_servers/order_server.py"
    check_server "return-server"       "backend/mcp_servers/return_server.py"
    check_server "knowledge-server"    "backend/mcp_servers/knowledge_server.py"
    check_server "user-profile-server" "backend/mcp_servers/user_profile_server.py"
    echo "=== Check Complete ==="
    exit 0
fi

echo "=== Starting E-Commerce Agent System ==="
echo ""

# Copy .env.example if .env doesn't exist
if [ ! -f .env ]; then
    cp .env.example .env
    echo "📝 Created .env from .env.example (edit to add API keys)"
fi

# Load environment
set -a
source .env 2>/dev/null || true
set +a

export PYTHONPATH="$SCRIPT_DIR/backend:$PYTHONPATH"

echo ""
echo "=== Starting Main Agent (FastAPI) ==="
echo "Backend API: http://localhost:${PORT:-8000}"
echo "API Docs:    http://localhost:${PORT:-8000}/docs"

cd "$SCRIPT_DIR" && python backend/main.py
