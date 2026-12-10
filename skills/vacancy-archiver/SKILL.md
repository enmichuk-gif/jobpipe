---
name: vacancy-archiver
description: Use when user sends job links, vacancy descriptions, or bot digests from any source. Archives each incoming message as its own file with an explicit message-boundary contract, a numbered manifest fixed before any file is created, and strict per-message naming msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt (no content-based slug, since one message may contain multiple vacancies).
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

**Одно входящее сообщение = один файл.** Несколько сообщений никогда не объединяются в один файл.

## Контракт границ сообщения (сегментация ДО записи)

Перед любым сохождением каждое входящее сообщение сегментируется по явному контракту границ. Граница одного сообщения определяется набором:

1. `message_id` — идентификатор сообщения на платформе (например, Telegram `message_id`);
2. разделитель `---`;
3. таймстамп сообщения (дата/время получения, `YYYYMMDD_HHMMSS`);
4. пустая строка (при вставке/пасте нескольких сообщений подряд — пустая строка между ними).

**Правило:** если граница сообщения не определена (нет `message_id`, нет разделителя `---`, нет таймстампа и нет разделительной пустой строки) — **не сохранять и не угадывать границы**. Спросить пользователя, где заканчивается одно сообщение и начинается другое, и дождаться ответа. Догадки о границах запрещены.

## Манифест сообщений

Перед созданием хоть одного файла зафиксировать манифест: пронумеровать все входящие сообщения от 1 до N и зафиксировать общее N. N берётся из манифеста и не меняется в ходе цикла.

## Цикл обработки (шаги 4–9 для каждого сообщения i из N)

Для каждого сообщения `i` из `N` выполнить шаги 4–9:

4. **Сегментировать** сообщение `i` по контракту границ (`message_id` / `---` / таймстамп / пустая строка). Без границ — спросить пользователя, не угадывать.
5. **Имя файла = ID**: `msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt`, где `<idx>` — порядковый номер из манифеста (1..N). Время + индекс снимают коллизию. Название не содержит названия вакансий, так как в одном сообщении может быть несколько вакансий. **Перезапись запрещена**: если файл с таким именем уже существует — зафиксировать ошибку, не перезаписывать.
6. **Сохранить** сообщение `i` как отдельный файл с заголовком и телом (см. «Что сохранять», «Имя файла»).
7. **Скопировать вложения** из кэша источника в `attachements/` и обновить путь в заголовке файла.
8. **Показать** пользователю путь к сохранённому файлу.
9. **Перейти** к следующему сообщению из манифеста (`i+1`), пока не пройдены все `N`.

Вакансии не извлекать, не оценивать и не писать accompanying письма без отдельного запроса — скилл только архивирует.

## Что сохранять

For EVERY message:

| Field | Where | Notes |
|-------|-------|-------|
| Message ID | In file header | Generate: `msg_<platform>_YYYYMMDD_HHMMSS_<idx>` |
| Source | In file header | Platform + chat/account name (e.g. `Telegram — DM с Евгением Мичуком (chat_id: 463669270)`) |
| Platform | In file header | `telegram`, `email`, `web`, `manual`, `bot`, etc. |
| Loaded at | In file header | Current date |
| Attachments | In file header + separate folder | List each file path |
| Type | In file header | `vacancy_links`, `vacancy_post`, `vacancy_digest`, `bot_digest` |
| Full body | In file body | Complete text, all links, all sections, timestamps, emojis |

## Where to save

**Base folder:** `/home/enmichuk/projects/jobpipe/data/input-messages/`

**Message file:** `/home/enmichuk/projects/jobpipe/data/input-messages/msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt`

**Attachments folder:** `/home/enmichuk/projects/jobpipe/data/input-messages/attachements/`

Copy every attachment (image, document, etc.) from the source cache into `attachements/`, then update the message file to point to the new path.

## Имя файла (формат идентификатора)

`msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt`

- `<platform>` — `telegram`, `email`, `web`, `manual`, `bot` и т.п. (фактический источник сообщения; хардкод Telegram-специфичных значений запрещён).
- `<YYYYMMDD>` и `<HHMMSS>` — дата и время получения/сохранения.
- `<idx>` — порядковый номер сообщения из манифеста (1..N).

Время + индекс снимают коллизию имён. Название файла **не содержит** названия/содержимого вакансий, так как в одном сообщении может быть несколько вакансий. Перезапись существующего файла запрещена.

## Формат содержимого файла

Каждое сообщение сохраняется в отдельный файл со следующей структурой:

```
================================================================
SAVED MESSAGE — LOCAL COPY
================================================================

ID: msg_<platform>_YYYYMMDD_HHMMSS_<idx>
Source: <platform and account/chat name>
Platform: <telegram|email|web|manual|bot|...>
Loaded at: <date> (сессия Hermes)
Attachment(s): N
  - Image: /home/enmichuk/projects/jobpipe/data/input-messages/attachements/<file>
Type: <type>
================================================================
ТЕЛО СООБЩЕНИЯ
================================================================
<full body>
================================================================
КОНЕЦ СООБЩЕНИЯ
================================================================
```

- ID — из имени файла без расширения (`msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>`).
- Source — платформа + название чата/аккаунта (например, `Telegram — DM с Евгением Мичуком (chat_id: 463669270)`).
- Platform — `telegram`, `email`, `web`, `manual`, `bot` и т.п.
- Loaded at — текущая дата.
- Attachment(s) — список путей к скопированным вложениям в `attachements/`.
- Type — `vacancy_links`, `vacancy_post`, `vacancy_digest`, `bot_digest`.
- Тело — полный текст сообщения exactamente как получен (все ссылки, таймстампы, эмодзи).

## Message formats to handle

### 1. Pure link list

Example:
```
https://hh.ru/vacancy/140151911
https://hirehi.ru/management/head-of-product-334017
```
Save as one message file `msg_telegram_20261210_120001_1.txt`. Type: `vacancy_links`.

### 2. Forwarded vacancy post with description

Example:
```
⚡️ Senior Product Manager / Head of Product | EdTech
Требования:
...
📎Как откликнуться?
Вакансия: [ссылка](https://...)
```
Save as `msg_telegram_20261210_120005_2.txt`. Type: `vacancy_post`.

### 3. Bot digest (multiple vacancies with timestamps)

Example:
```
[04.12.2026 18:40] Hirehi | Бот с вакансиями: Новая вакансия...
1. Менеджер по продукту...
```
Save as `msg_bot_20261210_120010_3.txt`. Type: `bot_digest`.

### 4. Message with attachment (image/screenshot)

Save text as `msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt`. Copy attachment to `attachements/`. Reference new path in the header.

## Примеры сохранения: N сообщений → N файлов

- 3 присланных подряд сообщения → 3 файла:
  - `msg_telegram_20261210_120001_1.txt`
  - `msg_telegram_20261210_120005_2.txt`
  - `msg_telegram_20261210_120010_3.txt`
- Контрпример: батч из 3 сообщений → **3 файла, НЕ один**. Один файл на несколько сообщений не сохраняется, даже если это «дайджест» или «пачка ссылок».
- Одно сообщение с парой ссылок → 1 файл (тип `vacancy_links`).

Устаревшие примеры batch/digest в одном файле (например, `message_hh_hirehi_batch_20261208.txt`) больше не применимы — заменены на правило «N сообщений → N файлов».

## What NOT to do

- Do not skip saving because links look obvious.
- Do not delete the original source cache file before copying to `attachements/`.
- Do not merge multiple messages into one file — each message = one file.
- Do not split one message into multiple files unless explicitly requested.
- Do not start scoring/cover letters without a separate request.
- Do not hardcode Telegram-specific values — use the actual source from the message.
- Do not guess message boundaries — if boundaries are missing, ask the user.
- Do not overwrite an existing file — collision-safe naming (`msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt`) + prohibited overwriting.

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
Без вакансий: 1 — "Всех зовем в гости в Валенсию"
Файлы:
- /home/enmichuk/projects/jobpipe/data/input-messages/msg_telegram_20261210_120001_1.txt
```

## Processing statistics (report after every batch)

After saving all messages from a batch, output a short report:

```
📊 Архивация завершена
Обработано сообщений: N (из манифеста)
Сохранено файлов: files_created
Скопировано вложений: N
Без вакансий: N — "<preview>"
Ошибок / расхождений: N (ожидалось N из манифеста, создано files_created файлов)
Файлы:
- /home/enmichuk/projects/jobpipe/data/input-messages/msg_..._1.txt
- /home/enmichuk/projects/jobpipe/data/input-messages/msg_..._2.txt
```

Обязательная строка отчёта: `Ошибок / расхождений: N` + ожидаемое N из манифеста.

## Verification

After saving, confirm for every message `i` from 1 to `N`:

- File exists at the printed path: `msg_<platform>_<YYYYMMDD>_<HHMMSS>_<i>.txt`
- Header contains ID, Source, Platform, Loaded at, Attachment(s), Type
- Body matches the user's message exactly (links, timestamps, emojis preserved)
- If attachment existed, file is in `attachements/` and header path is updated

**Hard check:** `files_created == N` (количество созданных файлов должно совпадать с N из манифеста). Если `files_created != N` — зафиксировать расхождение в отчёте (`Ошибок / расхождений: N`) и явно указать, какие сообщения из манифеста не wurden сохранены. Расхождение не замалчивается и не исправляется молчаливой перезаписью.