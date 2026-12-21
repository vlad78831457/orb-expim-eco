# db — база отдельно

Схема — только здесь, миграциями по порядку имён (`db/migrations/sqlite/NNN_*.sql`); код схему не создаёт.
Служба `db` в `compose.yaml` применяет миграции к тому `expim-db` и завершается; `api` стартует после неё.

Сейчас — SQLite (файл в своём томе). Переход на Postgres: папка `db/migrations/postgres/`, реализация интерфейсов
`core/src/expim/core/storage.py` и те же контрактные тесты `core/tests/test_storage.py` — модули не меняются.
