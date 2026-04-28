PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo $(CURDIR)/.venv/bin/python; else echo python3.11; fi)

.PHONY: install backend-dev dev migrate seed test lint frontend-dev

install:
	$(MAKE) -C backend install PYTHON="$(PYTHON)"

backend-dev:
	$(MAKE) -C backend dev PYTHON="$(PYTHON)"

dev: backend-dev

migrate:
	$(MAKE) -C backend migrate PYTHON="$(PYTHON)"

seed:
	$(MAKE) -C backend seed PYTHON="$(PYTHON)"

test:
	$(MAKE) -C backend test PYTHON="$(PYTHON)"

lint:
	$(MAKE) -C backend lint PYTHON="$(PYTHON)"

frontend-dev:
	cd frontend && npm run dev
