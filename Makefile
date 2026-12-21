# orb-expim-eco. Проверки — в Docker, без сети.
.PHONY: help test status

help: ## список команд
	@grep -E '^[a-z-]+:.*## ' Makefile | sed 's/:.*## /\t/'

test: ## проверка репозитория (Docker, без сети)
	docker compose build -q test
	docker compose run --rm test

status: ## открытое из think/: ждёт тебя, проверить, хвосты, план, идеи (Docker)
	docker compose build -q test
	docker compose run --rm test bb tools/status.clj
