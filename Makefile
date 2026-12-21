# EXPIM — прототип. Всё в Docker; тесты — без сети. Части: core, gateways, modules/*, api, web, db.
.PHONY: help up down test test-all pytest web-test check status demo screens

T ?=
SET ?= zadanie
NET ?= $(notdir $(CURDIR))_default
WHEELS ?=

help: ## список команд
	@grep -E '^[a-z-]+:.*## ' Makefile | sed 's/:.*## /\t/'

up: ## запустить всё: веб http://localhost:8080, API http://localhost:8000/docs (первый запуск — с демо-данными)
	docker compose up --build -d db api web
	@echo "веб: http://localhost:8080   API: http://localhost:8000/docs"

down: ## остановить (данные — в томе expim-db)
	docker compose down

test: ## тесты изменённого по сетке tests.edn (git diff main...HEAD + рабочее дерево)
	@docker compose build -q test
	@runs=$$({ git diff --name-only main...HEAD; git status --porcelain | cut -c4-; } | sort -u | \
	  docker compose run -T --rm test bb tools/grid.clj tests.edn --pick) || exit 1; \
	echo "по сетке:"; echo "$$runs" | sed 's/^/  /'; \
	echo "$$runs" | while read -r c; do $$c || exit 1; done

test-all: pytest web-test check ## все тесты

pytest: ## тесты Python (T=путь — одна часть); Docker, без сети
	@docker compose build -q pytest
	docker compose run --rm pytest $(T)

web-test: ## веб: tsc + vitest; Docker, без сети
	@docker compose build -q web-test
	docker compose run --rm web-test

check: ## проверки репозитория, трассировка требований, карта модулей; Docker, без сети
	@docker compose build -q test
	docker compose run --rm test

status: ## открытое из think/ всех частей
	@docker compose build -q test
	docker compose run --rm test bb tools/status.clj

demo: ## пересоздать тестовые данные шлюзов (детерминированно)
	docker run --rm --network none -u $$(id -u):$$(id -g) -v $(PWD):/r -w /r -e PYTHONPATH=/r/core/src:/r/gateways/src python:3.12-slim python -m expim.gateways.demo gateways/fixtures

screens: ## скриншоты: стек поднят (make up); SET=zadanie|demo, NET=<сеть стека>, WHEELS=<папка колёс без сети>; PNG → docs/screens
	mkdir -p docs/screens
	docker run --rm --network $(NET) -u $$(id -u):$$(id -g) -e HOME=/tmp \
	  -v $(PWD)/tools/screens:/s:ro -v $(PWD)/docs/screens:/out $(if $(WHEELS),-v $(abspath $(WHEELS)):/wheels:ro) \
	  mcr.microsoft.com/playwright/python:v1.49.0-jammy sh -c "pip install -q --user $(if $(WHEELS),--no-index --find-links /wheels) playwright==1.49.0 && python /s/shoot.py http://web /out $(SET)"
