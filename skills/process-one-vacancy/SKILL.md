---
name: process-one-vacancy
description: Process one user-submitted vacancy from scratch in order: save a new message artifact, fetch and save a new raw source artifact, extract new input text, parse to a new JSON artifact, then save through MCP. Record every pre-success failure in one standard format.
---

# Process one vacancy

Use this skill when the user forwards one vacancy message, vacancy text, or a link and asks to process it.

## Directories

Create the directories when needed. Store all paths relative to the repository root.

- `data/process-one-vacancy-messages/<stem>.txt` — original user message, exactly as received.
- `data/raw/<stem>.<ext>` — original response/file returned for the vacancy URL, saved unchanged (for example, `.html` or `.pdf`). For user-supplied vacancy text without a URL, save that text as `.txt`.
- `data/cleaned/<stem>.txt` — vacancy text extracted from the raw response and cleaned of markup/layout noise without summarizing or changing its meaning. This is the text used for parsing.
- `data/parsed/<stem>.json` — structured vacancy JSON, written after successful parsing and before calling MCP.
- `data/failed/<stem>.json` — a failure record in the standard schema below, for any failure before MCP confirms success.

Use a stable sanitized source plus external vacancy ID as the base `<stem>` when available; otherwise use a short hash of the original message. For every invocation, create a new file for each stage reached (message, raw, input, parsed), adding a collision-safe suffix to the base name as needed. Never overwrite prior files. A reprocessing attempt starts from the original message or URL and must not reuse artifacts from an earlier attempt, even if they appear complete or valid. This applies to both first-time processing and retrying a failed vacancy. The only persisted state reused from a failed card is its identity/source metadata and retry bookkeeping, not its stage artifacts.

## Authoritative workflow

Before processing any vacancy, read `workflow.yaml` in this skill directory and execute it as the authoritative state machine. The YAML defines the only valid stage order, transition gates, stop conditions, and success condition. Do not skip, reorder, merge, or infer completion of a stage. A stage is complete only when its listed output exists and its success check passes. Follow the workflow's failure transition immediately when a stage fails; do not continue downstream.

This `SKILL.md` supplies the data schemas, extraction and parsing rules, and artifact details referenced by the workflow. Apply both files: where they overlap, `workflow.yaml` controls sequencing and transitions, while this file controls the content and format of artifacts. If the workflow file is missing, unreadable, invalid, or contradicts this skill, stop before processing and report that blocker; do not silently fall back to an improvised sequence.

The workflow is a mandatory procedural contract for the agent, not an optional checklist. Before each transition, check its preconditions; after each stage, check its postconditions and update the current stage mentally from the workflow's `id`. Do not claim a save or ingestion succeeded without the evidence specified there. Never send an application or Telegram message; the user performs those actions manually.

### Data and extraction rules used by the workflow

- For a URL, retrieve the source with an available fetch/browser tool. Preserve the actual response body/file when exposed. For hh.ru, open the exact URL in the in-app browser (`cua_repl`), verify the vacancy content is present, and use only documented APIs available in that session. Do not assume `fetch` exists inside page evaluation and do not treat an unavailable API as a source failure. Do not interact with response, login, phone, or application controls. If there is no URL, the user's supplied vacancy text is the source.
- Save the complete source response/file unchanged before extraction. Use the actual extension (`.html`, `.pdf`, etc.). If only rendered text or a DOM snapshot is available, save that capture unchanged in a clearly labeled `.txt` or `.dom.html` file; never call it the original HTTP response. Derive cleaned vacancy text only from the saved raw artifact, never from an unsaved browser view.
- Extract to `data/cleaned/<stem>.txt`. Remove interface chrome unrelated to the vacancy (response buttons, phone/login prompts, privacy notices, employer-question widgets, map controls, navigation, repeated headers/footers). Keep employer-authored vacancy content, including benefits, disclaimers, and application instructions. Preserve wording, punctuation, readable section and paragraph boundaries; do not summarize, translate, or invent content.
- Populate `requirements.must_have` only from explicit necessary criteria, and `requirements.nice_to_have` only from explicit preferred/optional criteria. Include named key skills when present. Do not turn employer promises or role duties into candidate requirements or infer requirements from the title. Use empty arrays if none are stated.
- Keep the employer name as stated in the employer field; do not merge a separate product brand into it. Preserve salary, currency, employment type, schedule, and work format as distinct fields; represent multiple allowed work formats without narrowing them. Before saving, compare every populated field with cleaned text, especially title, employer, location, salary/currency, work format, description, and requirements. Description contains vacancy-authored content, not page controls or unrelated widgets.
- Payload keys must exactly match the schema below; do not add bookkeeping fields such as `parsed_file`. `raw` and `raw_text` must both exactly equal the cleaned text file. Re-read the saved JSON and verify its shape and paths before MCP. `message_file`, `raw_file`, and `input_file` must point to the message, source capture, and cleaned text artifacts respectively; `input_file` must never point to the messages directory.
- Call `healthcheck` before `ingest_vacancy`, passing `{ "payload": <the exact parsed object saved in parsed_file> }`. Keep the parsed object in memory from serialization through the MCP call when possible. Never print a complete parsed payload to a shell and then copy its output back into a tool call: terminal output can be truncated or prefixed by warnings. If the in-memory object is unavailable, run `python tools/run_mcp.py data/parsed/<stem>.json`; this runner reads and validates the artifact and calls MCP in one process without routing the payload through console output. Do not write SQL or make duplicate decisions with an LLM. If MCP tools/server/connection are unavailable, or setup is explicitly missing/unconfigured, record an MCP-stage failure.
- Only a current `ingest_vacancy` response with `ok: true` proves success. Keep the parsed file and report `vacancy_id`; a saved JSON file, successful healthcheck, or plausible database state is not ingestion evidence. The tool does not report whether it inserted or updated a duplicate.
- If a local file-to-MCP handoff fails before `ingest_vacancy` is called, record the actual failing call (for example `tools/run_mcp.py`) and its exact returned error. Do not describe it as a database rejection or imply that an ingest response exists. The runner prints only a concise result and exits nonzero on validation, healthcheck, transport, or ingest failure.
- Each invocation, including a retry, creates fresh message, raw, cleaned input, and parsed artifacts for every stage reached; never reuse earlier stage artifacts. On failure, preserve all artifacts from this attempt, record the furthest completed stage, and do not move/delete the parsed file after an MCP failure. A later retry starts from the original message/URL and fetches anew.

## Parsed vacancy payload

Use this shape for the JSON file in `data/parsed/` and pass the same object to `ingest_vacancy`. Include all fields that are known from the source; unknown optional values may be `null` or omitted. `source` is required. At least one of `title`, `description`, or `raw` must be nonempty.

```json
{
  "source": "hh|telegram|other",
  "source_url": "https://...",
  "external_id": "...",
  "company": "...",
  "title": "...",
  "location": "...",
  "work_format": "...",
  "salary_from": 0,
  "salary_to": 0,
  "currency": "...",
  "description": "...",
  "requirements": {"must_have": [], "nice_to_have": []},
  "raw": "Cleaned vacancy text extracted from the source response",
  "raw_text": "Exact copy of raw for database compatibility",
  "message_file": "data/process-one-vacancy-messages/<stem>.txt",
  "raw_file": "data/raw/<stem>.html",
  "input_file": "data/cleaned/<stem>.txt",
  "status": "new"
}
```

## Standard failure record

Every failed item uses this same JSON shape and field order. Keep all keys present; use `null` for unknown scalar values, `{}` for unknown requirements, and `null` for file paths that were never successfully written. `retry` is an integer and must be `0` when the failure record is first created. `failed_step` identifies the stage that failed (for example: `message_save`, `vacancy_load`, `raw_save`, `text_extract`, `input_save`, `parse`, `parsed_save`, `mcp_healthcheck`, or `mcp_ingest`). `last_successful_step` is one of `message_saved`, `vacancy_loaded`, `raw_saved`, `input_saved`, `parsed_saved`, or `null`.

Write `failure_reason` in Russian. It is a short factual label for the stage that failed, not an explanation invented by the model. For example: `Не удалось загрузить исходный текст вакансии.` or `MCP-сервис не подтвердил сохранение вакансии.` Do not infer why a tool or service failed beyond what it explicitly returned.

**MCP is not configured or available:** if the MCP server/tools are missing from the agent's available tools, the connection cannot be established, or an MCP response explicitly reports that MCP/database setup is missing or unconfigured, set `failure_reason` to: `MCP для БД не настроен или недоступен. Настройте MCP по инструкции в README.md.` This reason gives the user the next step; it does not replace the error evidence. If a function, tool, or service returned an error, keep `error_source` and `error_message` as required below: exact call name and exact returned message, unchanged. If no function, tool, or service returned an error (for example, the MCP tool is absent from the agent's tools), set both to `null`. Do not label an ordinary validation, database, or save error as an MCP configuration problem unless the returned result explicitly says the MCP setup is missing/unconfigured or the MCP server/tools/connection are unavailable.

`error_source` must identify the exact function, tool, or service call that returned the error (for example, the MCP tool name). `error_message` must contain the exact error text returned by that call, verbatim and in its original language. Do not translate, paraphrase, shorten, combine, or replace it with a model-generated message. If no function, tool, or service returned an error (for example, the source text was insufficient), set both `error_source` and `error_message` to `null`; state the observable condition in `failure_reason`. `failed_at` is the current ISO 8601 timestamp.

```json
{
  "status": "failed",
  "retry": 0,
  "source": "hh",
  "source_url": "https://hh.ru/vacancy/123456",
  "external_id": "123456",
  "company": null,
  "title": null,
  "location": null,
  "work_format": null,
  "salary_from": null,
  "salary_to": null,
  "currency": null,
  "description": null,
  "requirements": {},
  "raw": null,
  "raw_text": null,
  "message_file": "data/process-one-vacancy-messages/hh-123456.txt",
  "input_file": null,
  "raw_file": null,
  "parsed_file": null,
  "failed_step": "vacancy_load",
  "last_successful_step": "message_saved",
  "failure_reason": "Не удалось загрузить исходный текст вакансии.",
  "error_source": "function or service name from the actual call",
  "error_message": "Exact error text returned by the fetch tool, unchanged.",
  "failed_at": "2026-12-08T12:00:00+00:00"
}
```

If the failure record itself cannot be written, report that filesystem error and the last artifact that was successfully saved. Preserve source files already written. Do not claim a failed record exists unless its write succeeded.
