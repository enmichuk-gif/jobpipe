---
name: vacancy-archiver
description: Use when user sends job links, vacancy descriptions, or bot digests from any source. Saves message metadata, full text, and attachments to jobpipe data folder.
category: productivity
---

# Vacancy Archiver

## When to use

Every time the user sends:

- A list of job/hirehi/hh.ru/LinkedIn links
- A forwarded vacancy description (text)
- A bot digest (e.g. Hirehi bot, career channels)
- A message with attachments (screenshots, images)
- Any message containing vacancy links or descriptions, regardless of source (Telegram, email, web, manual paste, etc.)

Archive before any further processing (scoring, cover letters, outreach).

## What to save

For EVERY message:

| Field | Where | Notes |
|-------|-------|-------|
| Message ID | In file header | Generate: `msg_<source>_YYYYMMDD_<slug>` |
| Source | In file header | Platform + chat/account name (e.g. `Telegram — DM с Евгением Мичуком (chat_id: 463669270)`) |
| Platform | In file header | `telegram`, `email`, `web`, `manual`, `bot`, etc. |
| Loaded at | In file header | Current date |
| Attachments | In file header + separate folder | List each file path |
| Type | In file header | `vacancy_links`, `vacancy_post`, `vacancy_digest`, `bot_digest` |
| Full body | In file body | Complete text, all links, all sections, timestamps, emojis |

## Where to save

**Base folder:** `/home/enmichuk/projects/jobpipe/data/input-messages/`

**Message file:** `/home/enmichuk/projects/jobpipe/data/input-messages/message_<slug>_<date>.txt`

**Attachments folder:** `/home/enmichuk/projects/jobpipe/data/input-messages/attachements/`

Copy every attachment (image, document, etc.) from the source cache into `attachements/`, then update the message file to point to the new path.

## Message formats to handle

### 1. Pure link list

Example:
```
https://hh.ru/vacancy/140151911
https://hirehi.ru/management/head-of-product-334017
```
Save as `message_hh_hirehi_batch_20261208.txt`. Type: `vacancy_links`.

### 2. Forwarded vacancy post with description

Example:
```
⚡️ Senior Product Manager / Head of Product | EdTech
Требования:
...
📎Как откликнуться?
Вакансия: [ссылка](https://...)
```
Save as `message_edtech_pm_head_20261208.txt`. Type: `vacancy_post`.

### 3. Bot digest (multiple vacancies with timestamps)

Example:
```
[04.12.2026 18:40] Hirehi | Бот с вакансиями: Новая вакансия...
1. Менеджер по продукту...
```
Save as `message_hirehi_bot_20261208.txt`. Type: `bot_digest`.

### 4. Message with attachment (image/screenshot)

Save text as `message_<slug>_<date>.txt`. Copy attachment to `attachements/`. Reference new path in the header.

## Procedure (step-by-step)

1. **Acknowledge** receipt of the message.
2. **Create** `/home/enmichuk/projects/jobpipe/data/input-messages/` if it does not exist.
3. **Create** `/home/enmichuk/projects/jobpipe/data/input-messages/attachements/` if attachments exist.
4. **Write** the message file with header:

   ```
   ===============================================================
   SAVED MESSAGE — LOCAL COPY
   ===============================================================

   ID: msg_<source>_<slug>_<date>
   Source: <platform and account/chat name>
   Platform: <telegram|email|web|manual|bot|...>
   Loaded at: <date> (сессия Hermes)
   Attachment(s): N
     - Image: /home/enmichuk/projects/jobpipe/data/input-messages/attachements/<file>
   Type: <type>
   ===============================================================
   ТЕЛО СООБЩЕНИЯ
   ===============================================================
   <full body>
   ===============================================================
   КОНЕЦ СООБЩЕНИЯ
   ===============================================================
   ```

5. **Copy** any attachment from source cache to `attachements/` with its original filename.
6. **Update** the header attachment path to the new `attachements/` path.
7. **Show** the user the saved file path.
8. **Do not** process the vacancies (extract, score, cover letters) unless explicitly asked — this skill only archives.

## Examples of saved files

- `message_hcareers_vacancies_20261208.txt` — h.careers digest
- `message_edtech_pm_head_20261208.txt` — single forwarded vacancy
- `message_mbank_pm_20261208.txt` — single forwarded vacancy
- `message_cmo_igaming_20261208.txt` — vacancy with image attachment
- `message_hirehi_bot_20261208.txt` — Hirehi bot digest
- `message_hh_hirehi_batch_20261208.txt` — raw link list

## What NOT to do

- Do not skip saving because links look obvious.
- Do not delete the original source cache file before copying to `attachements/`.
- Do not merge multiple messages into one file — each message = one file.
- Do not split one message into multiple files unless explicitly requested.
- Do not start scoring/cover letters without a separate request.
- Do not hardcode Telegram-specific values — use the actual source from the message.

## Vacancy presence check (before saving)

Before saving any message, check whether it actually contains vacancy-related content. A message counts as having vacancies if it contains **any** of:

- Links to job boards: `hh.ru`, `hirehi.ru`, `h.careers`, `linkedin.com/jobs`, `my.hh.ru`, `lnkd.in/p/`
- Vacancy role keywords: `product manager`, `product owner`, `менеджер продукта`, `владелец продукта`, `head of product`, `ит-продукт`, `cpo`
- Vacancy section markers: `обязанности`, `требования`, `откликнуться`, `грейд`, `вилка`, `зарплата`, `вакансия`
- Bot digest markers: `бот с вакансиями`, `новая вакансия`, `фильтр`

**If the message contains NONE of the above:**

- Do **not** save a message file.
- Do **not** copy any attachments.
- Report it in the processing statistics as `Без вакансий: N` with the message preview (first 80 chars).
- Inform the user that the message was skipped because it contains no vacancies.

**Example skip report:**

```
📊 Архивация завершена
Обработано сообщений: 2
Сохранено файлов: 1
Скопировано вложений: 0
Без вакансий: 1 — "Всех зовем в гости в Валенсию"
Файлы:
- /home/enmichuk/projects/jobpipe/data/input-messages/message_hh_hirehi_batch_20261208.txt
```

## Processing statistics (report after every batch)

After saving all messages from a batch, output a short report:

```
📊 Архивация завершена
Обработано сообщений: N
Сохранено файлов: N
Скопировано вложений: N
Без вакансий: N — "<preview>"
Файлы:
- /home/enmichuk/projects/jobpipe/data/input-messages/message_1.txt
- /home/enmichuk/projects/jobpipe/data/input-messages/message_2.txt
```

## Verification

After saving, confirm:

- File exists at the printed path
- Header contains ID, Source, Platform, Loaded at, Attachment(s), Type
- Body matches the user's message exactly (links, timestamps, emojis preserved)
- If attachment existed, file is in `attachements/` and header path is updated
