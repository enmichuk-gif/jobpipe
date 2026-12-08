# Instructions for coding agents

## Tests

- When asked to write or change tests, use Python's standard-library `unittest` framework, matching the existing tests. Test modules must be discoverable as `test_*.py`; test classes should inherit from `unittest.TestCase`, and test methods should start with `test_`.
- Do not add pytest tests or require pytest to run the test suite.
- After changing tests or implementation code, run the full suite with `python -m unittest discover -s tests -v`. If the project virtual environment is in use, run the equivalent command with its Python executable (on Windows: `.venv\Scripts\python.exe -m unittest discover -s tests -v`; on Linux/macOS: `.venv/bin/python -m unittest discover -s tests -v`).
