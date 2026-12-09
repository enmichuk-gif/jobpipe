"""MCP interface used by Hermes; all persistence logic stays in vacancies.py."""
from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any, Callable

from mcp.server.fastmcp import FastMCP

from .vacancies import connect, ingest_vacancy as save_vacancy

mcp = FastMCP("jobpipe-vacancies")
LOG_PATH = Path(__file__).resolve().parents[1] / "logs" / "mcp_calls.jsonl"


def _log_call(function: Callable[..., dict]) -> Callable[..., dict]:
    """Write one structured record for each MCP tool invocation."""
    @wraps(function)
    def wrapped(*args: Any, **kwargs: Any) -> dict:
        call_id = str(uuid.uuid4())
        started = time.monotonic()
        record: dict[str, Any] = {
            "call_id": call_id,
            "function": function.__name__,
            "started_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            result = function(*args, **kwargs)
        except Exception as exc:
            record.update(
                status="error",
                duration_ms=round((time.monotonic() - started) * 1000, 2),
                error_type=type(exc).__name__,
                error=str(exc),
            )
            _write_log(record)
            raise
        record.update(
            status="ok" if result.get("ok") else "error",
            duration_ms=round((time.monotonic() - started) * 1000, 2),
            result=result,
        )
        _write_log(record)
        return result

    return wrapped


def _write_log(record: dict[str, Any]) -> None:
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        logging.getLogger(__name__).exception("Could not write MCP call log")


@mcp.tool()
@_log_call
def ingest_vacancy(payload: dict) -> dict:
    """Validate, deduplicate deterministically, and upsert one parsed vacancy."""
    conn = connect()
    try:
        return save_vacancy(conn, payload)
    finally:
        conn.close()


@mcp.tool()
@_log_call
def healthcheck() -> dict:
    """Check that the configured SQLite database can be opened."""
    conn = connect()
    try:
        conn.execute("SELECT 1")
        return {"ok": True, "service": "jobpipe-vacancies", "database": "sqlite"}
    finally:
        conn.close()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
