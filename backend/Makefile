PYTHON ?= $(shell if [ -x ../.venv/bin/python ]; then echo ../.venv/bin/python; elif [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3.11; fi)

.PHONY: install dev migrate seed test lint

install:
	$(PYTHON) -m pip install ".[dev]"

dev:
	$(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

migrate:
	$(PYTHON) -m alembic upgrade head

seed:
	$(PYTHON) -m app.seed.demo_seed

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .
