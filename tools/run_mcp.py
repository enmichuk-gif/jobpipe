import asyncio
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser(description="Validate and ingest one parsed vacancy via MCP.")
parser.add_argument("parsed_file", help="Path to a parsed vacancy JSON, relative to the repository root or absolute")
args = parser.parse_args()
parsed_path = Path(args.parsed_file)
if not parsed_path.is_absolute():
    parsed_path = ROOT / parsed_path
parsed_path = parsed_path.resolve()


def artifact_path(field: str) -> Path:
    value = parsed.get(field)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty artifact path")
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f"{field} points outside the repository")
    return path

# ---------- Шаг 6: валидация parsed ----------
if not parsed_path.is_relative_to(ROOT):
    raise ValueError("parsed_file must be inside the repository")
parsed = json.loads(parsed_path.read_text(encoding="utf-8-sig"))
input_path = artifact_path("input_file")
message_path = artifact_path("message_file")
raw_path = artifact_path("raw_file")
input_text = input_path.read_text(encoding="utf-8-sig")

errors = []

# raw и raw_text должны совпадать с содержимым input
if parsed.get("raw") != input_text:
    errors.append("raw != contents(data/cleaned)")
if parsed.get("raw_text") != input_text:
    errors.append("raw_text != contents(data/cleaned)")

# пути должны указывать на существующие артефакты этого запуска
for field, path in (("message_file", message_path), ("raw_file", raw_path),
                    ("input_file", input_path)):
    if parsed[field] != path.relative_to(ROOT).as_posix():
        errors.append(f"{field} does not match the normalized artifact path")
    if not path.exists():
        errors.append(f"{field} path does not exist: {path}")

# input_file не должен указывать на data/process-one-vacancy-messages/
inp = parsed.get("input_file", "")
if inp.startswith("data/process-one-vacancy-messages/"):
    errors.append("input_file points to data/process-one-vacancy-messages/")

# обязательные ключи схемы
expected_keys = {"source", "source_url", "external_id", "company", "title", "location",
                 "work_format", "salary_from", "salary_to", "currency", "description",
                 "requirements", "raw", "raw_text", "message_file", "raw_file",
                 "input_file", "status"}
extra = set(parsed) - expected_keys
missing = expected_keys - set(parsed)
if extra:
    errors.append(f"unexpected keys: {sorted(extra)}")
if missing:
    errors.append(f"missing keys: {sorted(missing)}")
if not any(parsed.get(k) for k in ("title", "description", "raw", "raw_text")):
    errors.append("title/description/raw/raw_text are all empty")

if errors:
    raise ValueError("Parsed payload validation failed: " + "; ".join(errors))
print(f"Validated {parsed_path.relative_to(ROOT).as_posix()}")

# ---------- Шаг 7: MCP ----------
from mcp.client.stdio import stdio_client, StdioServerParameters

windows_entry = ROOT / ".venv" / "Scripts" / "jobpipe-mcp.exe"
if windows_entry.exists():
    server_params = StdioServerParameters(command=str(windows_entry), args=[], cwd=str(ROOT))
else:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "jobpipe.mcp_server"],
        cwd=str(ROOT),
    )

async def main():
    async with stdio_client(server_params) as (read, write):
        from mcp.client.session import ClientSession
        async with ClientSession(read, write) as session:
            await session.initialize()

            hc = await session.call_tool("healthcheck", {})
            if not response_ok(hc):
                raise RuntimeError(f"healthcheck did not return ok: true: {response_summary(hc)}")

            ing = await session.call_tool("ingest_vacancy", {"payload": parsed})
            print(response_summary(ing))

            return ing


def response_data(result):
    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)
        if text:
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                return data
    return {}


def response_ok(result):
    return not getattr(result, "isError", False) and response_data(result).get("ok") is True


def response_summary(result):
    data = response_data(result)
    if data:
        return json.dumps(data, ensure_ascii=False)
    return " ".join(getattr(item, "text", "") for item in getattr(result, "content", []) or [])

if __name__ == "__main__":
    try:
        result = asyncio.run(main())
        sys.exit(0 if response_ok(result) and response_data(result).get("vacancy_id") else 1)
    except Exception as exc:
        print(f"MCP ingestion failed: {exc}", file=sys.stderr)
        sys.exit(1)
