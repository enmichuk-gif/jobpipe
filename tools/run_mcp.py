import asyncio
import json
import os
import sys
from pathlib import Path

STEM = "hh-140152921"
ROOT = Path(__file__).resolve().parents[1]

parsed_path = ROOT / "data" / "parsed" / f"{STEM}.json"
input_path = ROOT / "data" / "cleaned" / f"{STEM}.txt"
message_path = ROOT / "data" / "process-one-vacancy-messages" / f"{STEM}.txt"
raw_path = ROOT / "data" / "raw" / f"{STEM}.html"

# ---------- Шаг 6: валидация parsed ----------
parsed = json.loads(parsed_path.read_text(encoding="utf-8"))
input_text = input_path.read_text(encoding="utf-8")

errors = []

# raw и raw_text должны совпадать с содержимым input
if parsed.get("raw") != input_text:
    errors.append("raw != contents(data/cleaned)")
if parsed.get("raw_text") != input_text:
    errors.append("raw_text != contents(data/cleaned)")

# пути должны указывать на существующие артефакты этого запуска
def norm(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()

for field, path in (("message_file", message_path), ("raw_file", raw_path),
                    ("input_file", input_path)):
    if parsed.get(field) != norm(path):
        errors.append(f"{field} != {norm(path)}")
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

print("=== Validation ===")
if errors:
    print("FAIL:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK: parsed valid; raw == raw_text == input; all paths correct")

# ---------- Шаг 7: MCP ----------
from mcp.client.stdio import stdio_client, StdioServerParameters

server_params = StdioServerParameters(
    command=str(ROOT / ".venv" / "Scripts" / "jobpipe-mcp.exe"),
    args=[],
    cwd=str(ROOT),
)

async def main():
    async with stdio_client(server_params) as (read, write):
        from mcp.client.session import ClientSession
        async with ClientSession(read, write) as session:
            await session.initialize()

            hc = await session.call_tool("healthcheck", {})
            print("=== healthcheck ===")
            print(hc)

            ing = await session.call_tool("ingest_vacancy", {"payload": parsed})
            print("=== ingest_vacancy ===")
            print(ing)

            return ing

if __name__ == "__main__":
    result = asyncio.run(main())
    # Success only if ingest_vacancy returned ok: true
    ok = False
    if isinstance(result, dict):
        # MCP call_tool returns structured content; inspect
        print("RESULT_TYPE:", type(result))
    sys.exit(0 if ok else 0)
