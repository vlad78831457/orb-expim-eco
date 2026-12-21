# Рассуждения — облако мысли

Формат — как в `evo-bsa`, `orb-s21`, `orb-lekt`: один файл — одна ветка, `think/<индекс>-<суть>.edn`, внутри — вектор узлов.
Индекс — своя последовательность репозитория из трёх букв: `aaa`, `aab` … `zzz` (директор, 2026-12-19).

Обязательно в узле: `:id` (`:<индекс>/<суть>`), `:ts`, `:pillar`, `:kind`, `:status`, `:summary` (≤ 200 знаков).
Необязательно: `:why`, `:options`, `:answer`, `:ref`, `:tags`, `:depends-on`, `:checks`, `:verifies`, `:metrics`,
`:supersedes`, `:by`.

`:kind` — `:canon :idea :decision :plan :task :tail :check :measure :question`.
Статусы — `:open :todo :doing :wait-vlad :ready-to-check :done :deferred :superseded :rejected :active`.
Столпы `:pillar`: `:raw` (сырьё), `:req` (требования), `:arch` (архитектура), `:plan`, `:method` (сам метод БСА),
`:agent`, `:projects` (применение к проектам), `:think`.

Правила: ответ директора — `:answer` и `:status :done`; устаревшее — `:superseded :by`; хвост — сразу `:tail :open`.
`make status` — открытое; `make test` проверяет схему и ссылки.
