.DEFAULT_GOAL := help

POETRY ?= poetry
PORT ?= 8000

.PHONY: help install dev start test lint format format-check typecheck lock-check check

help:
	@printf '%s\n' \
	  'make install       Install locked dependencies' \
	  'make dev           Start the local server with reload' \
	  'make start         Start the local server without reload' \
	  'make test          Run tests' \
	  'make lint          Run Ruff lint checks' \
	  'make format        Format Python source and tests' \
	  'make format-check  Check formatting without changes' \
	  'make typecheck     Run strict mypy checks' \
	  'make lock-check    Validate project and lockfile consistency' \
	  'make check         Run all checks and tests' \
	  'Override the server port with PORT=8001.'

install:
	$(POETRY) sync

dev:
	$(POETRY) run uvicorn src.main:create_app --factory --host 127.0.0.1 --port $(PORT) --reload

start:
	$(POETRY) run uvicorn src.main:create_app --factory --host 127.0.0.1 --port $(PORT)

test:
	$(POETRY) run pytest

lint:
	$(POETRY) run ruff check .

format:
	$(POETRY) run ruff format .

format-check:
	$(POETRY) run ruff format --check .

typecheck:
	$(POETRY) run mypy

lock-check:
	$(POETRY) check --lock

check: lock-check lint format-check typecheck test
