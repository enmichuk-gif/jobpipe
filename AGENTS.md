# Instructions for coding agents

## Язык ответов

Все ответы пользователям — всегда на русском языке, независимо от языка вопроса. Пишите по-русски, даже если пользователь спрашивает на другом языке.

## Tests

- When asked to write or change tests, use Python's standard-library `unittest` framework, matching the existing tests. Test modules must be discoverable as `test_*.py`; test classes should inherit from `unittest.TestCase`, and test methods should start with `test_`.
- Do not add pytest tests or require pytest to run the test suite.
- After changing tests or implementation code, run the full suite with `python -m unittest discover -s tests -v`. If the project virtual environment is in use, run the equivalent command with its Python executable (on Windows: `.venv\Scripts\python.exe -m unittest discover -s tests -v`; on Linux/macOS: `.venv/bin/python -m unittest discover -s tests -v`).

## Helper code for tests

- All helper/support code used by tests must live only under `tests/tools/` (e.g. `tests/tools/build_parsed.py`, `tests/tools/run_mcp.py`).
- Code under `tests/tools/` is forbidden to import or use in skills (`skills/*`) and in the main project code (`jobpipe/`). It exists solely to support tests.
- Do not move helper code out of `tests/tools/`; do not reference `tests/tools/` from outside tests.
