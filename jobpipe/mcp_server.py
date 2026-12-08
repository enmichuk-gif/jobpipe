"""MCP interface used by Hermes; all persistence logic stays in vacancies.py."""
from mcp.server.fastmcp import FastMCP

from .vacancies import connect, ingest_vacancy as save_vacancy

mcp = FastMCP("jobpipe-vacancies")


@mcp.tool()
def ingest_vacancy(payload: dict) -> dict:
    """Validate, deduplicate deterministically, and upsert one parsed vacancy."""
    conn = connect()
    try:
        return save_vacancy(conn, payload)
    finally:
        conn.close()


@mcp.tool()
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
