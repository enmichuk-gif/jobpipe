---
name: retry-failed-vacancies
description: Retry exactly one vacancy card from data/failed per invocation, choosing the oldest by modification time. Start again from its original message or URL and create fresh artifacts for each reached stage, then persist through MCP upsert. Move successful cards to data/failed/done, terminal dead-link cards to data/failed/done, and update other failures in place.
---

# Retry failed vacancies

Use this skill when asked to retry one card from the existing `data/failed/` vacancy queue. Each invocation processes at most one card and then stops. For first-time processing of a new vacancy, use [process-one-vacancy](../process-one-vacancy/SKILL.md).

## Queue selection

1. Work from the repository root. Read only direct `*.json` files in `data/failed/`; never include `data/failed/done/` or other subdirectories.
2. Select exactly one card: the direct `*.json` file with the oldest filesystem modification time (`LastWriteTime` / `st_mtime`). Break equal-time ties by filename, case-insensitively. Do not select or process another card during this invocation, regardless of whether the selected card succeeds or fails. If the selected file disappears before it can be read, stop; do not fall through to the next oldest file. A later invocation can process the next card.

## Retry one card from the beginning

1. Read and validate only the selected queue card's vacancy identity and original source fields (`source`, `source_url`, `external_id`, and the original message text available from the request or `message_file`). Never select another queue card. Do not inspect prior `raw_file`, `input_file`, or `parsed_file` contents to decide where to resume; do not discover or reuse matching artifacts. Keep prior files untouched on disk. Start this attempt's card state with artifact references cleared and parsed vacancy details reset (`company`, `title`, `location`, `work_format`, salary fields, `currency`, `description`, `requirements`, `raw`, and `raw_text`); populate them only from stages successfully completed during this attempt. Preserve the card's identity/source fields and retry count until success or failure is recorded.
2. Restart the full processing pipeline as defined by [process-one-vacancy](../process-one-vacancy/SKILL.md), beginning with a fresh copy of the original message saved under `data/process-one-vacancy-messages/` and a new fetch of the source URL (or original user-supplied vacancy text when there is no URL). Write a new collision-safe artifact for each reached stage: message, raw, input, and parsed. Never overwrite or reuse files from previous attempts. Update the selected card's artifact references only after each new artifact is successfully written. If a stage fails, record the failure and stop; do not fall back to older saved artifacts. If the source URL is absent/invalid and there is no original vacancy text to process, record the failure and stop. Before treating a source failure as retryable, apply the terminal dead-link checks below. These checks are specific to this retry skill and do not change the first-time processing procedure in `process-one-vacancy`.
3. Before MCP, reconcile the card's latest vacancy fields and artifact references with this attempt's newly written payload, preserving vacancy identity and source fields. Do not carry forward stale parsed details from an earlier attempt unless they are supported by the newly fetched source.
4. Call MCP `healthcheck`, then `ingest_vacancy` with the exact newly written parsed payload. A prior parsed artifact or database-looking file is not proof of database success; only the current `ingest_vacancy` response with `ok: true` confirms this attempt. `ingest_vacancy` must continue to use its upsert behavior for previously saved or uncertain records; do not make duplicate decisions yourself.
5. After `ok: true`, set the card's `status` to `processed`, increment its integer `retry` by exactly one, and move the updated original card to `data/failed/done/<same filename>`. This increment applies on successful retries as well as retries that fail before MCP confirms success; do not increment merely because an attempt started. The successful card in `done/` must have `status: "processed"`. Create `data/failed/done/` if needed. If that destination exists, choose a collision-safe name; never overwrite it or leave an active-queue copy. If updating or moving the card fails after MCP confirms success, restore the original `retry` and `status` values if the card remains in the active queue, and report that database save succeeded but queue cleanup failed. Do not mark the MCP processing as failed.

## Terminal dead-link cases

During a retry, classify the source as terminally unavailable when the current fetch/API response provides any of these explicit signals:

- HTTP status `404` or `410`.
- The saved response/page text explicitly says the vacancy or posting was removed, expired, archived, or not found. Recognize equivalent Russian and English markers, including: `Вакансия не найдена`, `Вакансия удалена`, `Вакансия больше не актуальна`, `Объявление удалено`, `Срок публикации истёк`, `Вакансия в архиве`, `Страница не найдена`, `Такой вакансии больше нет`, `Not found`, `Vacancy expired`, `Job posting removed`, and `This job is no longer available`.
- A source API explicitly indicates absence/deletion, for example `error: vacancy_not_found`, `status: deleted`, or `actual: false`.

When one of these signals is present, do not continue fetching, parsing, or calling MCP. Record the current attempt as a failure using the normal failure fields, increment `retry` by exactly one, keep `status: "failed"`, set `failed_step` and `last_successful_step` to the furthest stages actually reached, and put the specific reason in `failure_reason` (use the terminal classification `source_removed` or `vacancy_expired` as appropriate). Preserve the exact response error in `error_source` and `error_message` when an HTTP/API call returned it; for page-text markers with no tool error, use `null` for both. Then move the updated card from `data/failed/` to `data/failed/done/<same filename>`, creating `data/failed/done/` if needed and choosing a collision-safe name if necessary. Do not leave an active-queue copy. This terminal routing applies only to retries from `data/failed/`; first-time processing through `process-one-vacancy` must continue to create/update the failure card in `data/failed/` for later review.
## When a retry fails

If any step fails before MCP confirms success, update the same JSON card in place, then stop this invocation. Do not process a second card:

- Increment its integer `retry` by exactly one for this failed retry attempt. Do not increment it merely because a retry was started; count it only when recording the failure.
- Update `failed_step`, `last_successful_step`, `failure_reason`, `error_source`, `error_message`, and `failed_at` to describe this latest attempt. Do not leave stale error details from the previous attempt. Apply the standard failure-reason rules from [process-one-vacancy](../process-one-vacancy/SKILL.md): write the reason in Russian, preserve exact returned error text, and use `null` for `error_source` and `error_message` if no function/tool/service returned an error.
- Keep paths to artifacts from earlier attempts on disk, but do not retain them in the active card. For each artifact successfully written during this attempt, update the corresponding `message_file`, `raw_file`, `input_file`, or `parsed_file` path to the new relative path. For stages not reached this time, leave their paths `null`; do not use older files as input or claim those stages succeeded in `last_successful_step`. Preserve the existing card's vacancy identity and source fields; update parsed vacancy details only when supported by the newly fetched source.
- For an MCP-not-configured/unavailable failure, use the exact user-facing `failure_reason` required by the processing skill and preserve any returned MCP error verbatim.
- If the failed card cannot be updated, report the filesystem error and stop processing; do not skip it and risk losing the increment or latest error.

## Completion report

After the selected card is handled, report its filename, whether it succeeded and moved to `data/failed/done/`, was classified as a terminal dead link and moved to `data/failed/done/`, or remains in `data/failed/`, and any error updating or moving it. A terminal dead-link card remains `status: "failed"`; do not describe it as successfully processed. If `data/failed/` contains no direct JSON cards, report that the queue is empty. Do not report a card as successfully ingested unless MCP confirmed `ok: true` and its failed card was moved to `data/failed/done/`.
