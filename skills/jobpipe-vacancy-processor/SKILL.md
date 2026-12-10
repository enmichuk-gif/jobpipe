---
name: jobpipe-vacancy-processor
description: Process one vacancy message from data/input-messages/, extract structured job data, save as JSON card in data/input/.
---

# Jobpipe Vacancy Processor

Processes strictly **one** unprocessed vacancy message from `data/input-messages/`, extracts structured job data, and saves it as a JSON card in `data/input/`. Works with any vacancy source domain.

## Trigger

There is at least one `.txt` file in `data/input-messages/` that has not yet been processed.

## Behavior

- If `data/input-messages/in_progress/` contains a file, that file IS the message to process (a previous run crashed) — resume it, do not pick a new one. Select the oldest file by sorting mtimes in code, never by eyeballing `ls` output.

1. Find the **oldest** `.txt` file in `data/input-messages/` by modification time.
2. If no `.txt` files exist, report: `No unprocessed messages in data/input-messages/` and stop.
3. Create `data/input-messages/in_progress/` if missing and **move** the selected file there (not copy). Verify the file is no longer in `data/input-messages/` — its original location must be empty of that file. All further work is done from this moved file.
4. Read the message body (between `ТЕЛО СООБЩЕНИЯ` and `КОНЕЦ СООБЩЕНИЯ` markers).
5. Parse vacancies from the body. Common formats include:
   - `🏢 Title (Project) (Link) в Company` + `Grade, Location` line
   - Single vacancy: title line, `Требования:`/`Условия:`, `Вакансия: [текст](URL)`
   - Bare link list: one URL per line
   - Numbered list with location/company markers and `Откликнуться на сайте: URL`
   - Image attachment: transcribed text becomes `raw`; if no link, use `https://t.me/<contact>` as `link`
   The parser must handle any URL domain, not only sources seen before.
6. For each vacancy extract:
   - `link` — URL without query parameters (strip everything after `?`)
   - `link_id` — last path segment of the URL (keeps hyphens)
   - `title` — vacancy title
   - `grade` — seniority level (Senior, Middle, Руководитель, Ведущий, Старший, Head Of Product, etc.)
   - `company` — hiring company
   - `project` — project/tribe name (only if not a work format keyword)
   - `location` — city/region
   - `work_format` — remote/hybrid/office format
   - `raw` — full description as a single line
   - `source_file` — original message filename
   - `source` — domain from the link (e.g. `example.com`, `jobs.site.ru`, etc.); always derived from the link domain, never from the message header
7. Save each vacancy as a separate JSON file in `data/input/`.
8. **Filename rule**: `{source}_{company}_{title}_{grade}_{link_id}.json` — include only fields that are filled; skip empty ones (never use `unknown`). `link_id` keeps hyphens (UUIDs).
9. **Idempotency**: same vacancy from the same source → same filename; re-processing overwrites the same file.
10. Create `data/input/`, `data/input-messages/processed/`, `data/input-messages/failed/`, `data/input-messages/in_progress/` if missing.
11. Write a processing result header at the top of the message now located in `data/input-messages/in_progress/` (before its existing content):
    - If zero vacancies were extracted and this is not an error (message is not a vacancy, e.g. a resume/CV, digest without jobs, or casual text): header line `# Результат: не вакансия — в сообщении не найдено вакансий`. Move the message from `in_progress/` to `data/input-messages/processed/`.
    - If one or more vacancies were extracted: header lines `# Результат: успешно обработано — извлечено N вакансий(и)` followed by `# Созданные файлы:` with one line per created JSON card (`- <filename>`). Move the message from `in_progress/` to `data/input-messages/processed/`.
12. After moving the message to `processed/` or `failed/`, verify that the processed message file is no longer present in `data/input-messages/in_progress/`; the folder itself may still contain other files.
13. If extraction fails (parser error, missing required fields, file write error, etc.): move to `data/input-messages/failed/`, prepend an error header line (`# ERROR: <reason>\n# RETRY: 0\n\n`) and add `"retry": 0` to the card.

## Output example

```json
{
  "link": "https://example.com/job/44cd9a3b-730a-4c4b-858e-f2cbf1fc4869",
  "link_id": "44cd9a3b-730a-4c4b-858e-f2cbf1fc4869",
  "title": "Старший Go-разработчик, ML Workflow",
  "grade": "Senior",
  "company": "Ozon",
  "project": "",
  "location": "Москва",
  "work_format": "",
  "raw": "Старший Go-разработчик, ML Workflow (https://...) в Ozon Senior, Москва",
  "source_file": "message_hcareers_vacancies_20261208_2.txt",
  "source": "example.com"
}
```

## Constraints
- Process strictly **one message per invocation** (the oldest unprocessed one).
- Never invent data; only extract what is present in the message.
- If `data/input-messages/` has no `.txt` files, report that no messages are available.
- Do not include `unknown` or empty segments in filenames.
- The `source` field is always derived from the link domain, never from the message header.
- The skill must not hardcode any specific source domain; any URL domain is supported.
- Execute this skill yourself with file tools: read the message and extract fields by understanding the text. Writing scripts/parsers/programs to implement this skill is forbidden.
- File moves are strictly one-way: input-messages/ → in_progress/ → processed/ | failed/. Never move a message backwards, never re-queue from processed/ or failed/.
- Never rewrite the message body — the only allowed modification is prepending the header. Never change file mtimes (`touch` is forbidden): mtime is the queue ordering key.
- Never delete or modify cards in data/input/ that were not created by this invocation.
- Fix forward only: a wrong card is corrected by overwriting the same filename (idempotency); a wrong header — by editing the header lines. Never roll back message state to fix a result.
- One attempt per invocation. On error: complete the failed/ path once, then stop and report. On ambiguity: stop and ask the user. No retries, no manual state "cleanup".
- Extract grade/company/location only from the vacancy's own block (title line, grade line, Компания:/Формат:, hashtags) — never from other roles enumerated in a digest body.
- Before writing ANY file, validate all cards: link non-empty, title non-empty and ≠ link_id, company is a name (not a sentence fragment). Filename ≤ 200 bytes UTF-8; if longer, truncate title only, never link_id.