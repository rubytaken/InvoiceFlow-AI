# Contributing

[Turkce](CONTRIBUTING.tr.md)

1. Fork the repository and create a focused branch.
2. Create a Python 3.11 virtual environment.
3. Install development dependencies with `python -m pip install -r requirements-dev.txt`.
4. Add or update tests for behavior changes.
5. Run `python -m ruff check app dashboard scripts tests`.
6. Run `python -m pytest -q`.
7. Open a pull request using the repository template.

Keep changes scoped, never commit `.env` or real invoice data, and document
user-facing behavior in both English and Turkish when applicable.
