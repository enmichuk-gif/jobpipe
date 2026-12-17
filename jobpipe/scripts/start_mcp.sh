#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

# 1. Остановить старые процессы MCP, иначе они продолжат висеть в памяти со старым кодом
echo "[1/4] Остановка старых процессов MCP..."
pkill -9 -f "jobpipe.mcp_server" 2>/dev/null || true
sleep 1

# 2. Удалить скомпилированный байт-код, чтобы новый процесс точно прочитал .py с диска
echo "[2/4] Очистка скомпилированного байт-кода..."
find jobpipe -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# 3. Запустить свежий процесс в фоне, чтобы скрипт вернул управление терминалу.
#    mcp.run() работает на stdin (stdio transport), поэтому stdin должен оставаться открытым,
#    иначе сервер падает с "I/O operation on closed file". sleep infinity удерживает stdin открытым.
echo "[3/4] Запуск свежего MCP-сервера в фоне..."
export PYTHONDONTWRITEBYTECODE=1
sleep infinity | .venv/bin/python -m jobpipe.mcp_server > logs/mcp_server.log 2>&1 &
sleep 1
MCP_PID=$(pgrep -f "python -m jobpipe.mcp_server" | head -1)
echo "$MCP_PID" > logs/mcp_server.pid

# 4. Сообщить о результате и вернуть управление
echo "[4/4] Проверка, что сервер стартовал..."
if [ -n "$MCP_PID" ] && kill -0 "$MCP_PID" 2>/dev/null; then
    echo "Готово. MCP-сервер запущен (PID: $MCP_PID)."
    echo "Логи: logs/mcp_server.log"
    echo "Управление возвращено в терминал."
else
    echo "ОШИБКА: MCP-сервер не запустился. Смотрите логи: logs/mcp_server.log"
    exit 1
fi
