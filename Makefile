# EXPIM — прототип. Всё в Docker; тесты — без сети.
.PHONY: help up down test pytest check status demo

help: ## список команд
	@grep -E '^[a-z-]+:.*## ' Makefile | sed 's/:.*## /\t/'

up: ## запустить: http://localhost:8000 (первый запуск — с демо-данными)
	docker compose up --build -d app
	@echo "открыть: http://localhost:8000   API: http://localhost:8000/docs"

down: ## остановить (данные — в томе expim-data)
	docker compose down

test: pytest check ## все проверки

pytest: ## тесты кода (Docker, без сети)
	docker compose build -q pytest
	docker compose run --rm pytest

check: ## проверки репозитория и трассировка требований (Docker, без сети)
	docker compose build -q test
	docker compose run --rm test

status: ## открытое из think/
	docker compose build -q test
	docker compose run --rm test bb tools/status.clj

demo: ## пересоздать демо-данные (детерминированно)
	docker run --rm --network none -v $(PWD)/src:/src:ro -v $(PWD)/data:/data -w /src -e PYTHONPATH=/src python:3.12-slim python -m expim.demo /data/demo
