#!/usr/bin/env bash
#
# start.sh - Start DeerFlow services without Nginx
#
# Starts LangGraph, Gateway, and Frontend directly.
# Frontend connects to backend via env vars (no Nginx proxy needed).
#
# Usage:
#   ./start.sh          # Start all services
#   ./start.sh stop     # Stop all services

set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

LOGS_DIR="$REPO_ROOT/logs"
mkdir -p "$LOGS_DIR"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ── Load .env ────────────────────────────────────────────────────────────────
if [ -f "$REPO_ROOT/.env" ]; then
    set -a
    source "$REPO_ROOT/.env"
    set +a
fi

# ── Stop ─────────────────────────────────────────────────────────────────────
stop_services() {
    echo "Stopping all services..."
    pkill -f "langgraph dev" 2>/dev/null || true
    pkill -f "uvicorn app.gateway.app:app" 2>/dev/null || true
    pkill -f "next dev" 2>/dev/null || true
    pkill -f "next start" 2>/dev/null || true
    pkill -f "next-server" 2>/dev/null || true
    sleep 1
    echo -e "${GREEN}All services stopped${NC}"
}

if [ "${1:-}" = "stop" ]; then
    stop_services
    exit 0
fi

# ── Preflight checks ────────────────────────────────────────────────────────
if [ ! -f "$REPO_ROOT/config.yaml" ]; then
    echo -e "${RED}config.yaml not found. Run 'make config' first.${NC}"
    exit 1
fi

# ── Stop existing services ───────────────────────────────────────────────────
stop_services

# ── Wait for port ────────────────────────────────────────────────────────────
wait_for_port() {
    local port=$1
    local name=$2
    local timeout=${3:-60}
    local elapsed=0

    while ! lsof -i ":$port" -P -n 2>/dev/null | grep -q LISTEN; do
        if [ $elapsed -ge $timeout ]; then
            echo -e "${RED}$name failed to start on port $port after ${timeout}s${NC}"
            echo "  Check $LOGS_DIR for details"
            exit 1
        fi
        sleep 1
        elapsed=$((elapsed + 1))
    done
    echo -e "  ${GREEN}$name started on localhost:$port${NC} (${elapsed}s)"
}

# ── Banner ───────────────────────────────────────────────────────────────────
echo ""
echo "=========================================="
echo "  Starting DeerFlow (no Nginx)"
echo "=========================================="
echo ""

# ── 1. LangGraph Server ─────────────────────────────────────────────────────
echo "Starting LangGraph server..."
cd "$REPO_ROOT/backend"
uv run langgraph dev \
    --host 127.0.0.1 --port 2024 \
    --allow-blocking --no-browser \
    > "$LOGS_DIR/langgraph.log" 2>&1 &
wait_for_port 2024 "LangGraph" 60

# ── 2. Gateway API ───────────────────────────────────────────────────────────
echo "Starting Gateway API..."
uv run uvicorn app.gateway.app:app \
    --host 0.0.0.0 --port 8001 --reload \
    > "$LOGS_DIR/gateway.log" 2>&1 &
wait_for_port 8001 "Gateway API" 30

# ── 3. Frontend ──────────────────────────────────────────────────────────────
echo "Starting Frontend..."
cd "$REPO_ROOT/frontend"
pnpm dev > "$LOGS_DIR/frontend.log" 2>&1 &
wait_for_port 3000 "Frontend" 120

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "=========================================="
echo -e "  ${GREEN}All services are running${NC}"
echo "=========================================="
echo ""
echo "  Frontend:  http://localhost:3000"
echo "  Gateway:   http://localhost:8001"
echo "  LangGraph: http://localhost:2024"
echo ""
echo "  Logs:      $LOGS_DIR/"
echo "  Stop:      ./start.sh stop"
echo ""
