---
name: process-one-vacancy
description: Process one user-submitted vacancy from scratch in order: save a new message artifact, fetch and save a new raw source artifact, extract new input text, parse to a new JSON artifact, then save through MCP. Record every pre-success failure in one standard format.
---

# Process one vacancy

Use this skill when the user forwards one vacancy message, vacancy text, or a link and asks to process it.

## Источник обработки (обязательно перед шагом Message)

Источник вакансии определяется только из текущего вызова и не берётся из артефактов прошлых запусков:
- Если в сообщении есть ссылка на вакансию или текст вакансии — обрабатываем именно её; файл запуска содержит текст сообщения.
- Если сообщение не содержит ссылки и текста — режим очереди: взять старейший `*.json` напрямую в `data/input/` (не заходить во вложенные папки), переместить его в `data/input/done/<имя>.json` (создать папку при необходимости, не перезаписывать существующий), извлечь `link` из карточки, сохранить файл запуска с относительным путём к перемещённой карточке: `data/input/done/<имя>.json`. Далее обрабатывать по извлечённой ссылке как `source_url`.
- Запрещено подставлять ссылку, `<stem>` или артефакты из старых файлов в `data/process-one-vacancy-messages/`, `data/raw/`, `data/cleaned/`, `data/parsed/` от предыдущих попыток. Каждый запуск создаёт новые артефакты с collision-safe суффиксом к базовому `<stem>`.

## Directories

Create the directories when needed. Store all paths relative to the repository root.

- `data/process-one-vacancy-messages/<stem>.txt` — original user message, exactly as received.
- `data/raw/<stem>.<ext>` — original response/file returned for the vacancy URL, saved unchanged (for example, `.html` or `.pdf`). For user-supplied vacancy text without a URL, save that text as `.txt`.
- `data/cleaned/<stem>.txt` — vacancy text extracted from the raw response and cleaned of markup/layout noise without summarizing or changing its meaning. This is the text used for parsing.
- `data/parsed/<stem>.json` — structured vacancy JSON, written after successful parsing and before calling MCP.
- `data/failed/<stem>.json` — a failure record in the standard schema below, for any failure before MCP confirms success.

Use a stable sanitized source plus external vacancy ID as the base `<stem>` when available; otherwise use a short hash of the original message. For every invocation, create a new file for each stage reached (message, raw, input, parsed), adding a collision-safe suffix to the base name as needed. Never overwrite prior files. A reprocessing attempt starts from the original message or URL and must not reuse artifacts from an earlier attempt, even if they appear complete or valid. This applies to both first-time processing and retrying a failed vacancy. The only persisted state reused from a failed card is its identity/source metadata and retry bookkeeping, not its stage artifacts.

## Режим без входного параметра: обработка очереди data/input

Если в сообщении пользователя нет ссылки на вакансию и нет текста вакансии (входной параметр не передан), скилл переходит в режим обработки очереди карточек вакансий:

1. Найти все файлы `*.json` напрямую в `data/input/` (не заходить во вложенные папки). Если файлов нет — сообщить: `В папке data/input нет карточек вакансий.` и остановиться.
2. Выбрать ровно одну карточку: файл с самой старой датой изменения (st_mtime). При равных датах — по имени файла без учёта регистра.
3. Перед обработкой переместить выбранную карточку из `data/input/` в `data/input/done/<имя файла>.json` (не копировать). Создать `data/input/done/` при необходимости. Проверить, что файл больше не находится в `data/input/` — его исходное местоположение должно быть пустым. **Также удалить любые сопутствующие файлы `Zone.Identifier` (Windows ADS-артефакты, отображаемые в WSL как `<имя файла>.json:Zone.Identifier` или `<имя файла>.jsonZone.Identifier`), оставшиеся в `data/input/` после перемещения основного файла.** Все дальнейшие ссылки на карточку в этом вызове ведут на перемещённый файл в `data/input/done/`. Если в `data/input/done/` уже существует файл с таким именем, не перезаписывать его — добавить коллизионно-безопасный суффикс к имени. Базовый `<stem>` — имя файла карточки без расширения. Обрабатывать только эту карточку в текущем вызове, затем остановиться.
4. Прочитать карточку как JSON. Извлечь ссылку на вакансию из поля `link`.
5. Если поле `link` отсутствует, пустое или не является абсолютным http(s)-URL — ошибочная ситуация. Создать файл запуска `data/process-one-vacancy-messages/<stem>.txt`, содержащий относительный путь к карточке: `data/input/done/<имя файла>.json`. Затем создать карточку неудачной обработки `data/failed/<stem>.json` по стандартной схеме failure record: `status: "failed"`, `retry: 0`, `failed_step: "vacancy_load"`, `last_successful_step: "message_saved"`, `failure_reason` пишите по-русски как краткую фактическую метку (например: `В карточке вакансии не найдена ссылка на вакансию (поле link отсутствует или пустое).`), `error_source` и `error_message` равны `null` (ни один инструмент или сервис не возвращал ошибку), `failed_at` — текущая метка ISO 8601. Заполните `source`, `source_url`, `external_id` из карточки, где они есть; остальные поля по схеме failure record — `null` или `{}`. Сохраните уже созданный файл запуска; MCP не вызывать.
6. Если ссылка извлечена успешно — создать файл запуска `data/process-one-vacancy-messages/<stem>.txt`, содержащий относительный путь к карточке вакансии: `data/input/done/<имя файла>.json`. Затем обработать вакансию по основной логике скилла, начиная со шага **Load**, используя извлечённую ссылку как `source_url`. Сохранять артефакты каждого достинутого этапа (message, raw, input, parsed) с collision-safe суффиксом к базовому `<stem>`, не перезаписывая существующие файлы. Базовый `<stem>` — имя файла карточки без расширения.

## Required processing order

1. **Message:** save the user's original message unchanged to `data/process-one-vacancy-messages/<stem>.txt`. If this write fails, stop and attempt a standard failure record with `failed_step: "message_save"`.
2. **Load:** if the message includes a vacancy URL, retrieve the URL response or downloadable source file using an available fetch/browser tool. Preserve the actual response body/file when the tool exposes it. For HTML, save the response as `.html`; for PDF, save the bytes as `.pdf`; for other formats, use the actual format's extension. For hh.ru, open the exact vacancy URL in the in-app browser (`cua_repl`) and verify the vacancy content is present. In browser automation, use only APIs actually documented and available in that session. Do not assume `fetch` exists inside a page evaluation context, and do not retry an unavailable API as if it were a source failure. Do not interact with response, login, phone, or application controls. If the message contains vacancy text without a link, that text is the source. A load error stops this attempt and is recorded; a later retry starts again from the original message/URL and fetches anew.
3. **Raw:** save the complete source response/file unchanged to `data/raw/<stem>.<ext>` before extracting text. Do not rewrite, clean, summarize, translate, or convert the raw artifact. If the fetch/browser tool exposes only rendered page text or a DOM snapshot, it may be saved unchanged as a clearly labeled `.txt` or `.dom.html` capture (never describe it as the original HTTP response); extract `input` from that saved capture and record the real file paths. If no source content or capture can be obtained or saved, stop and create the standard failure record. Never mark a stage successful based only on what was visible before it was saved.
4. **Input text:** extract vacancy text from the saved raw artifact and write the cleaned text to `data/cleaned/<stem>.txt`. For HTML, remove markup and page chrome while preserving vacancy wording and structure; for PDF, extract its text while preserving wording and section structure. Do not summarize, translate, or invent content. If no reliable text can be extracted, treat it as an extraction failure. If extraction or saving the cleaned text fails, stop and create the standard failure record.
   - Remove interface chrome and interaction prompts that are not part of the vacancy: apply/respond buttons, phone or login prompts, privacy notices, employer-question widgets and suggested questions, map controls, navigation, and repeated headers/footers. Keep employer-authored vacancy content, including benefits, disclaimers, and application instructions.
   - Preserve readable section and paragraph boundaries. Do not concatenate headings, labels, list items, or adjacent paragraphs into one run-on line. Normalize layout whitespace, but do not rewrite wording or punctuation.
   - The saved `input` must be derived from the saved `raw` artifact, not from an unsaved browser view. If the browser exposes only rendered text or a DOM snapshot, save that capture unchanged as permitted above, label its actual format accurately, and clean from that saved file.
5. **Parse:** parse only the cleaned text in `data/cleaned/<stem>.txt`, and only after that file was successfully saved. Extract fields faithfully; do not invent missing values. If parsing errors or the text does not contain enough information to identify and describe the vacancy, stop and create the standard failure record. Do not call MCP.
   - Populate `requirements.must_have` from explicit requirements in the vacancy (experience, skills, qualifications, responsibilities that are stated as necessary); populate `requirements.nice_to_have` only from explicitly preferred or optional criteria. Include named key skills when present. Do not turn employer promises or role duties into candidate requirements, and do not infer requirements from the title alone. If the source states none, use empty arrays.
   - Keep employer identity as stated in the employer field, even when the vacancy text describes a product brand separately. Do not merge the brand into the company name. Preserve salary, currency, employment type, schedule, and work format distinctly when the source provides them; represent multiple allowed work formats without implying only one.
   - Before saving, compare every populated field against the cleaned text. In particular, verify title, employer, location, salary bounds/currency, work format, description, and requirements. `description` should contain vacancy-authored content, not page controls or unrelated widgets.
6. **Parsed:** write the complete structured payload to `data/parsed/<stem>.json`. Its `raw` and `raw_text` values must contain the cleaned text from `data/cleaned/<stem>.txt` (for database compatibility), not the raw artifact bytes. `message_file`, `raw_file`, and `input_file` hold relative paths to the original message, saved source artifact, and cleaned text respectively. Do not call MCP until this file was successfully written. If writing fails, create the standard failure record with the extracted fields and exact file error; `parsed_file` is null because the file was not saved successfully. Before MCP, verify that each path field points to the artifact it names; in particular, `input_file` must never point to `data/process-one-vacancy-messages/`.
   - The payload keys are exactly the keys in the schema below. Do not add bookkeeping fields such as `parsed_file` to the vacancy payload. `parsed_file` belongs only in a failure record.
   - Re-read the written JSON and validate its shape and paths. Confirm `raw == raw_text == contents(data/cleaned/<stem>.txt)`, `message_file`, `raw_file`, and `input_file` point to the correct existing artifacts, and the payload identifies this source and external ID. Do not proceed to MCP if any check fails; correct the artifact or record the failure at `parsed_save`.
7. **MCP:** call `healthcheck` and then call `ingest_vacancy` with `{ "payload": <the exact parsed object> }`. If the MCP server or its tools are unavailable, or the MCP connection/database setup is explicitly reported as missing or unconfigured, treat this as an MCP-stage failure. Do not write SQL or make duplicate decisions with an LLM.
8. **Success:** consider processing complete only when `ingest_vacancy` returns `ok: true`. Keep the parsed payload in `data/parsed/` with its processing status (normally `new`); do not create a failed record. Report its `vacancy_id`. When retrying a failed card, the retry skill marks that queue card `status: "processed"` after MCP confirms success and before moving it to `data/failed/done/`. The tool does not report whether it inserted or updated a duplicate.
   - A completed local `parsed` file, a successful `healthcheck`, or a plausible database state does not prove ingestion. Record/report success only from the current `ingest_vacancy` response with `ok: true` and its `vacancy_id`. If that response is absent, interrupted, or not `ok: true`, follow the failure procedure and do not claim success.
9. **Failure:** if any step before successful MCP save fails, stop processing and create/update `data/failed/<stem>.json` using the standard failure schema. Keep every successfully written message, raw artifact/capture, cleaned input text, and parsed JSON in place. Record the furthest stage actually saved in `last_successful_step` and point artifact fields at files successfully written in this attempt; retain earlier files on disk without reusing them. On retry, create fresh artifacts from the start. In particular, an MCP/database save failure does not remove or move the parsed JSON from this attempt; the next retry still fetches and parses anew, then sends its new payload through MCP upsert.
10. Never send an application or Telegram message. The user performs those actions manually.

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
  "responsibilities": [...],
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
  "responsibilities": [],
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
