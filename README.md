# Jobpipe: локальный конвейер вакансий

Репозиторий принимает вакансии через MCP-сервер и сохраняет их в локальную SQLite-БД. В проекте есть два отдельных скилла: один обрабатывает новую вакансию, другой повторно обрабатывает карточки из `data/failed/`. MCP-сервер отвечает за валидацию, детерминированную дедупликацию и upsert; агент не пишет SQL и не отправляет отклики.

## Скиллы

### `process-one-vacancy` — обработка новой вакансии

Файл: [`skills/process-one-vacancy/SKILL.md`](skills/process-one-vacancy/SKILL.md).

Используй этот скилл, когда пользователь прислал вакансию, текст вакансии или ссылку и просит обработать её впервые. Скилл описывает полный путь одной вакансии: сохранить исходное сообщение в `data/process-one-vacancy-messages/`, загрузить и точно обозначить исходный ответ или браузерный захват в `raw`, извлечь очищенный текст в `input`, сформировать JSON в `parsed` и сохранить вакансию через MCP. При очистке удаляй интерфейсные кнопки, телефонные и privacy-подсказки, виджеты вопросов и прочую навигацию; сохраняй авторский текст, абзацы, заголовки и списки вакансии. Извлекай явные обязательные и желательные требования отдельно, не додумывая их. Перед MCP перечитай JSON и сверь схему, пути артефактов и точное равенство `raw`/`raw_text`/сохранённого `input`. Успех подтверждает только текущий ответ `ingest_vacancy` с `ok: true`; `healthcheck` и наличие parsed-файла недостаточны. При ошибке скилл задаёт формат карточки в `failed`.

### `retry-failed-vacancies` — повторная обработка ошибок

Файл: [`skills/retry-failed-vacancies/SKILL.md`](skills/retry-failed-vacancies/SKILL.md).

Используй этот скилл, когда пользователь просит повторно обработать карточку из `data/failed/`. За один запуск он выбирает строго одну карточку с самой ранней датой изменения и останавливается после её обработки. Каждый повтор проходит весь путь с начала: заново сохраняет исходное сообщение, загружает URL или использует исходный текст, затем создаёт новые raw, input и parsed артефакты для достигнутых этапов. Старые артефакты остаются на диске и не проверяются для возобновления. Сформированный заново payload отправляется через MCP upsert; успех подтверждается только свежим ответом `ingest_vacancy` с `ok: true`. При успехе скилл устанавливает `status: "processed"`, увеличивает `retry` на один и переносит карточку в `data/failed/done/`; при повторной ошибке оставляет карточку в `failed`, также увеличивает `retry` и обновляет сведения об ошибке. Если повторно подтверждена мёртвая ссылка (HTTP 404/410, явный маркер удаления/истечения/отсутствия или соответствующий ответ API), карточка сохраняет `status: "failed"`, получает `retry` +1 и переносится в `data/failed/done/`. Это исключение относится только к повторной обработке; скилл `process-one-vacancy` продолжает оставлять ошибочные карточки в `data/failed/` для разбора. Для следующей карточки запусти скилл снова.

### `jobpipe-vacancy-processor` — извлечение структурированных данных из сообщения

Файл: [`skills/jobpipe-vacancy-processor/SKILL.md`](skills/jobpipe-vacancy-processor/SKILL.md).

Используй этот скилл, когда нужно взять одно необработанное сообщение из `data/input-messages/`, извлечь из него структурированные данные вакансии и сохранить JSON-карточку в `data/input/`. Скилл обрабатывает строго одно сообщение за запуск — самое старое по дате изменения. Извлекает `link`, `link_id`, `title`, `grade`, `company`, `project`, `location`, `work_format`, `raw`, `source_file` и `source` (домен берётся из ссылки, а не из заголовка сообщения). Поддерживает любой домен来源, не зашивает конкретные сайты. Имя файла карточки по правилу `{source}_{company}_{title}_{grade}_{link_id}.json`, только заполненные поля, без `unknown`. Повторная обработка той же вакансии перезаписывает тот же файл. Результат записывается в заголовок исходного сообщения, после чего оно перемещается в `processed/` или `failed/` в зависимости от исхода.

### `vacancy-archiver` — архивация входящих сообщений с вакансиями

Файл: [`skills/vacancy-archiver/SKILL.md`](skills/vacancy-archiver/SKILL.md).

Используй этот скилл, когда пользователь присылает ссылки на вакансии, описания вакансий, бот-дайджесты или сообщения с вложениями из любого источника (Telegram, email, веб, ручная вставка). Скилл archives каждое входящее сообщение как отдельный файл в `data/input-messages/` по имени `msg_<platform>_<YYYYMMDD>_<HHMMSS>_<idx>.txt` с обязательным манифестом перед записью и контрактом границ сообщения (`message_id` / `---` / таймстамп / пустая строка). Вложения копируются в `data/input-messages/attachements/`. Скилл не извлекает и не оценивает вакансии — только архивирует. Перед сохранением проверяет наличие vacancy-контента (ссылки на доски вакансий, роли, маркеры секций); сообщения без вакансий пропускаются с отчётом `Без вакансий: N`.

## Инструкция для ИИ-агента

Работай из корня репозитория:

1. Прочитай этот README и `docs/00-brief.md`, затем выбери скилл по задаче: новая вакансия — `skills/process-one-vacancy/SKILL.md`, повторная обработка карточек `failed` — `skills/retry-failed-vacancies/SKILL.md`.
2. Используй Python 3.11 или новее. Если `.venv` отсутствует, создай и установи проект в окружение:

   ```powershell
   py -m venv .venv
   .venv\Scripts\python.exe -m pip install -e .
   ```

   На Linux/macOS:

   ```sh
   python3 -m venv .venv
   .venv/bin/python -m pip install -e .
   ```

3. До изменения кода запусти тесты стандартным `unittest` (pytest не нужен):

   ```powershell
   .venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

   ```sh
   .venv/bin/python -m unittest discover -s tests -v
   ```

4. При обработке вакансии следуй выбранному скиллу: обычная обработка — `skills/process-one-vacancy/SKILL.md`, очередь ошибок — `skills/retry-failed-vacancies/SKILL.md`.
5. Не отправляй отклики и сообщения: это делает пользователь вручную.

## Установка

Команды выполняются из корня репозитория. MCP SDK задаётся как зависимость в `pyproject.toml`:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
```

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

SQL-схема хранится отдельно в `db/schema/001_initial.sql`. Каталог `data/` исключён из Git.

## Подключение MCP

Перед регистрацией сервера установи зависимости проекта из корня репозитория. Команда MCP запускает локальный stdio-процесс Python; сервер использует `data/jobpipe.sqlite3` и не требует API-ключей.

### Codex

В репозитории уже создан `.codex/config.toml`:

```toml
[mcp_servers.jobpipe-vacancies]
command = ".venv/Scripts/python.exe"
args = ["-m", "jobpipe.mcp_server"]
cwd = "."
startup_timeout_sec = 20
tool_timeout_sec = 60

[mcp_servers.jobpipe-vacancies.env]
JOBPIPE_DB = "data/jobpipe.sqlite3"
```

Подключение:

1. Открой корень репозитория как проект Codex и доверь его, если приложение запросит подтверждение. Codex читает `.codex/config.toml` только в доверенных проектах.
2. Установи зависимости: `.venv\\Scripts\\python.exe -m pip install -e .` в PowerShell.
3. Перезапусти Codex для чтения конфигурации.
4. Проверь, что сервер `jobpipe-vacancies` и инструменты `healthcheck`, `ingest_vacancy` появились в MCP. В Codex CLI используй `codex mcp list`.

На Linux/macOS замени `command` на `.venv/bin/python`. Если проектный конфиг не загрузился, добавь этот же stdio-сервер через Codex Settings → MCP servers или в пользовательский `~/.codex/config.toml`; сохрани имя, аргументы, рабочую папку и `JOBPIPE_DB`.

### Hermes

Добавь сервер в пользовательский `~/.hermes/config.yaml`, сохранив уже существующие записи и добавив этот блок внутрь `mcp_servers`:

```yaml
mcp_servers:
  jobpipe-vacancies:
    command: "${workspaceFolder}/.venv/Scripts/python.exe"
    args: ["-m", "jobpipe.mcp_server"]
    cwd: "${workspaceFolder}"
    env:
      JOBPIPE_DB: "${workspaceFolder}/data/jobpipe.sqlite3"
```

На Linux/macOS используй `${workspaceFolder}/.venv/bin/python` вместо `Scripts/python.exe`. Если `mcp_servers` уже есть в конфиге, добавь только блок `jobpipe-vacancies`, не создавай второй одноимённый ключ. Альтернатива — запусти из корня репозитория:

```sh
hermes mcp add jobpipe-vacancies --command .venv/Scripts/python.exe --args -m jobpipe.mcp_server
```

На Linux/macOS используй `.venv/bin/python`. Проверь соединение командой `hermes mcp test jobpipe-vacancies`; затем перезапусти Hermes или выполни `/reload mcp`. Подключи скилл `skills/process-one-vacancy/SKILL.md` для новых вакансий и `skills/retry-failed-vacancies/SKILL.md` для очереди `data/failed/`.

### Другие MCP-клиенты

Добавь локальный stdio-сервер с рабочей папкой в корне репозитория:

- Windows: команда `.venv/Scripts/python.exe`;
- Linux/macOS: команда `.venv/bin/python`;
- аргументы: `-m jobpipe.mcp_server`;
- переменная окружения (необязательно): `JOBPIPE_DB=data/jobpipe.sqlite3`.

Пример настройки для клиента с конфигом JSON:

```json
{
  "mcpServers": {
    "jobpipe-vacancies": {
      "command": ".venv/Scripts/python.exe",
      "args": ["-m", "jobpipe.mcp_server"],
      "cwd": ".",
      "env": {"JOBPIPE_DB": "data/jobpipe.sqlite3"}
    }
  }
}
```

На Linux/macOS укажи `.venv/bin/python`. Если клиент не принимает относительный `command`, в его пользовательском конфиге укажи абсолютный путь к локальному окружению; не коммить такой путь.

После регистрации вызови `healthcheck` и убедись, что ответ содержит `ok: true`; также проверь, что клиент показывает `ingest_vacancy`. Не вызывай инструмент сохранения, пока соединение не подтверждено.

Для ручного запуска из корня репозитория:

```powershell
$env:JOBPIPE_DB = "data/jobpipe.sqlite3"
.venv\Scripts\python.exe -m jobpipe.mcp_server
```

```sh
JOBPIPE_DB=data/jobpipe.sqlite3 .venv/bin/python -m jobpipe.mcp_server
```

## MCP-контракт

- `healthcheck()` проверяет, что MCP-сервер может открыть SQLite-БД.
- `ingest_vacancy(payload)` валидирует одну вакансию, детерминированно вычисляет ключ дубля и выполняет upsert. Успешный ответ содержит `ok`, `vacancy_id`, `dedupe_key`, `status`, `created_at`, `updated_at`.

Контракт parsed JSON и обязательные поля payload описаны в скилле обработки вакансии; используй его как единственный пример формата для вызова `ingest_vacancy`.

Приоритет дедупликации: заданный `dedupe_key`, нормализованный `source_url`, пара `source + external_id`, затем стабильный набор `source/company/title/location`. При повторном upsert обновляются поля, но сохраняются ID и текущий статус записи.

## Тесты

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```sh
.venv/bin/python -m unittest discover -s tests -v
```
