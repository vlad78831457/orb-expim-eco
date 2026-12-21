# Задание 1. Архитектура и структура данных

Ответ на пять пунктов задания. Всё ниже работает в коде: схема — миграции [db/migrations/sqlite](../db/migrations/sqlite),
расчёт FIFO — [core/fifo.py](../core/src/expim/core/fifo.py), отчёт — [report.sql](../modules/finance/src/expim/modules/finance/report.sql).
Общая картина в трёх срезах (приложение, бизнес, аналитика) — [STRUCTURE.md](STRUCTURE.md).

## 1. Сущности и связи

| Сущность | Что это | Таблица |
|---|---|---|
| **Товар** | наш товар (артикул, название) — один на все площадки | `products` |
| **Карточка** | товар на площадке: свой id (Ozon sku / WB nmID), артикул на площадке, штрихкоды → наш товар | `listings` |
| **Факт (операция)** | день, вид, товар, кол-во, сумма, площадка, источник, версия | `facts` (+ представление `facts_current`) |
| виды фактов | `purchase` — поступление (партия), `sale`, `return`, `commission`, `logistics`, `ads`, `stock` (снимок остатка) | |
| **Распределение FIFO** | какая партия ушла в какую продажу, сколько штук, по какой цене | `fifo_allocations` |
| **Событие, задача** | для автоматизации процессов (не нужны для финансов) | `events`, `tasks` |

```mermaid
erDiagram
  PRODUCTS ||--o{ LISTINGS : "карточки на площадках (разные id)"
  PRODUCTS ||--o{ FACTS : "поступления, продажи, расходы"
  FACTS ||--o{ FIFO_ALLOCATIONS : "продажа (sale_source)"
  FACTS ||--o{ FIFO_ALLOCATIONS : "партия (lot_source)"
  PRODUCTS {
    text sku PK
    text name
  }
  LISTINGS {
    text mp PK "ozon | wb"
    text mp_id PK "id товара на площадке"
    text article "артикул продавца на площадке"
    text sku FK "наш товар"
    json barcodes
  }
  FACTS {
    int id PK
    date day
    text kind "purchase sale return commission logistics ads stock"
    text sku FK
    int qty
    real amount "сумма, руб; знак задаёт вид"
    text mp "NULL у поступления"
    text source "id операции у источника"
    int version "правка задним числом = новая версия"
    text warehouse
  }
  FIFO_ALLOCATIONS {
    text sale_source FK
    date sale_day
    text sku
    text mp
    text lot_source FK "NULL = не хватило партий"
    date lot_day
    int qty "у возврата отрицательное"
    real unit_cost
    real cost
  }
```

## 2. Структура БД

Схема — только миграциями: [001](../db/migrations/sqlite/001_facts.sql) факты, [002](../db/migrations/sqlite/002_catalog.sql)
товары и карточки, [003](../db/migrations/sqlite/003_fact_warehouse.sql) склад у факта,
[004](../db/migrations/sqlite/004_events_tasks.sql) события и задачи, [005](../db/migrations/sqlite/005_versions_fifo.sql) версии
фактов и FIFO. Главное:

```sql
CREATE TABLE facts (
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, kind TEXT NOT NULL, sku TEXT NOT NULL,
  qty INTEGER NOT NULL, amount REAL NOT NULL, mp TEXT, source TEXT NOT NULL, warehouse TEXT,
  version INTEGER NOT NULL DEFAULT 1, recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (source, version)
);  -- UPDATE и DELETE запрещены триггерами: журнал только дописывается
CREATE VIEW facts_current AS
  SELECT f.* FROM facts f WHERE f.version = (SELECT max(g.version) FROM facts g WHERE g.source = f.source);
CREATE TABLE fifo_allocations (sale_source TEXT, sale_day TEXT, sku TEXT, mp TEXT,
  lot_source TEXT, lot_day TEXT, qty INTEGER, unit_cost REAL, cost REAL);
```

**Почему один журнал фактов, а не таблицы «закупки», «продажи», «расходы».**
- Все отчёты собираются одинаково: из фактов.
- Новый вид операции — значение `kind`, а не новая таблица и новые JOIN.
- Повтор и правка задним числом решаются в одном месте: `source` + `version`.

Типы операций с разными полями (документ поставки, выплата площадки) встанут отдельными таблицами-документами, а их суммы — фактами.

## 3. Как связаны поступления, товары, продажи и финансовые операции

```mermaid
flowchart LR
  R["Поступление<br/>purchase: партия, кол-во, сумма"] -->|FIFO по дате| A[(fifo_allocations)]
  S["Продажа<br/>sale: площадка, кол-во, выручка"] --> A
  A -->|себестоимость продажи| P[Прибыль]
  S -->|выручка| P
  E["Расходы площадки<br/>commission · logistics · ads"] -->|по товару и площадке| P
  L[Карточка: id площадки → товар] -.-> S & E
  R -->|остаток партий × цена| ST[Деньги в остатках]
```

- **Товар** один. Продажа и расход приходят с id площадки, через карточку становятся «наш товар». На Ozon и WB у Товара А разные id (`OZ-1001` и `77001`) — см. [данные задания](../gateways/fixtures/zadanie).
- **FIFO** ([core/fifo.py](../core/src/expim/core/fifo.py)):
  - продажа берёт штуки из самых ранних партий, пришедших не позже дня продажи;
  - каждая строка распределения — «продажа ← партия, N шт × цена»;
  - не хватило партий — строка без партии и предупреждение, а не минус;
  - возврат кладёт штуки обратно в партию, из которой их продали последними.
- **Пересчёт с нуля** по всей истории при каждом изменении: поступление или правка продажи задним числом сразу меняют себестоимость всех следующих продаж. Распределение пишется в `fifo_allocations`, его читает SQL-отчёт.
- **Остаток** — непроданные штуки партий × цена партии на конец периода.

## 4. Интеграция с API Ozon и Wildberries

```mermaid
flowchart LR
  subgraph шлюз
    T["транспорт: HTTP к API<br/>или мок (тесты, демо)"] --> P["разбор: ответ → факты,<br/>карточки, остатки"]
  end
  OZ[Ozon Seller API] --> T
  WB[WB API] --> T
  P --> SY["sync: сначала карточки,<br/>потом операции и остатки"] --> J[(журнал фактов)]
  SY --> RP["отчёт синхронизации:<br/>новых, изменённых, неразобранных"]
```

- **Шлюз = транспорт + разбор.** Мок-сервер отвечает как API: те же пути, листание, фильтр дат. Тесты без сети проверяют боевой разбор ([docs/GATEWAYS.md](GATEWAYS.md), [gateways/](../gateways)).
- **Источники:**
  - Ozon — `/v3/product/*` (карточки), `/v3/finance/transaction/list` (операции), `/v2/analytics/stock_on_warehouses` (остатки);
  - WB — `content/v2/get/cards/list`, `reportDetailByPeriod`, `supplier/stocks`.
- **Ключ операции** — id у площадки (`operation_id`, `rrd_id`) в `source`:
  - повтор с тем же содержанием не пишется;
  - с другим — новая версия (правка задним числом);
  - история остаётся.
- **Неразобранное** (хранение, штрафы, неизвестный товар) не теряется — оно в отчёте синхронизации.
- **Перед боем** поля сверяются по текущей документации: Ozon переводит финансы на `/v1/finance/accrual/*`, WB обновляет отчёт о реализации. Меняются только файлы разбора.

## 5. Новые модули без переработки основы

```mermaid
flowchart TB
  core["core: общие данные, хранилище за интерфейсом, шина событий, реестр"]
  m1[catalog] & m2[finance] & m3[product_efficiency] & m4[inventory] & m5[automation] --> core
  m6["новый модуль<br/>manifest.json + api.router + свои bsa/tests"]:::new -.-> core
  classDef new stroke-dasharray: 5 5
```

- **Модуль — папка** `modules/<id>/`: `manifest.json` (что читает, пишет, от чего зависит), расчёт чистыми функциями, свой контроллер, свои требования и тесты. Реестр подключает модуль сам, `app.py` не меняется.
- **Модули не зовут друг друга.** Связь идёт через общие данные и шину событий. Например, склад сообщает «кончается», автоматизация ставит задачу.
- **Не хватает общих данных** — миграция расширения. Так в прототипе добавлены остатки (`stock`, склад у факта) и версии фактов; старые модули не менялись, тест это доказывает.
- **Доказано делом.** Готовы 5 модулей (каталог, финансы, эффективность, склад, задачи), ещё 7 лежат в карте с порядком постройки — [bsa/karta/moduli.edn](../bsa/karta/moduli.edn). Проверка `make check` падает, если карта разошлась с кодом.

## Обоснование решений

| Решение | Почему | Цена |
|---|---|---|
| Python + FastAPI + SQLite | запуск одной командой, без сервера БД; FastAPI даёт API со страницей `/docs` | при нескольких пользователях — Postgres (хранилище за интерфейсом, модули не меняются) |
| журнал фактов только на дописывание + версии | правки задним числом без потери истории; отчёт за прошлый месяц можно воспроизвести | исправление — новой версией, не правкой |
| FIFO с нуля по всей истории | правило простое и верное при правках задним числом | на больших объёмах — пересчёт от даты изменения (задание 3) |
| отчёт на SQL поверх распределения | отчёт проверяем и переносим; тот же текст пойдёт в Postgres | распределение надо держать свежим (пересчёт перед отчётом) |
| React + TypeScript, отдельный контейнер | веб не знает про базу, только API | сборка Node в образе |
