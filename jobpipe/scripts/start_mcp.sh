#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

# 1. Остановить старые процессы MCP, иначе они продолжат висеть в памяти со старым кодом
pkill -f "jobpipe.mcp_server" 2>/dev/null || true
sleep 1

# 2. Удалить скомпилированный байт-код, чтобы новый процесс точно прочитал .py с диска
find jobpipe -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# 3. Запустить свежий процесс из текущего кода
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m jobpipe.mcp_server
