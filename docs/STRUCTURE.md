# Структура: приложение · бизнес · аналитика

Три среза одной системы. **Приложение** — из каких частей она собрана и как они связаны. **Бизнес** — кто в компании
что делает и где система ведёт работу. **Аналитика** — какие данные откуда приходят и какие показатели из них считаются.
Схемы mermaid показываются прямо на GitHub.

Источники истины — код и карта: модули и общие данные — [bsa/karta](../bsa/karta), правила процессов —
[rules.json](../modules/automation/src/expim/modules/automation/rules.json), расчёты — `modules/*/src/.../calc.py`.

---

## 1. Приложение

### Части и связи

```mermaid
flowchart LR
  subgraph src[Источники]
    OZ[Ozon Seller API]
    WB[WB API]
    CSV[CSV-выгрузки]
  end
  subgraph gw[gateways]
    T[транспорт: HTTP или мок]
    P[разбор → факты, карточки, остатки]
    S[sync]
  end
  subgraph core[core]
    C[общие данные: Fact, Product, Listing, Event, Task]
    ST[(storage: интерфейс)]
    BUS((шина событий))
    REG[реестр модулей]
  end
  subgraph mod[modules]
    CAT[catalog]
    EFF[product_efficiency]
    INV[inventory]
    AUT[automation]
  end
  DB[(db: SQLite + миграции)]
  API[api: FastAPI, контроллеры]
  WEB[web: React + TS, nginx]

  OZ & WB --> T --> P --> S --> ST
  CSV --> P
  ST --- DB
  CAT & EFF & INV --> ST
  CAT -- catalog.new_product --> BUS
  INV -- кончается, залежался --> BUS
  EFF -- убыток --> BUS
  BUS --> AUT --> ST
  REG --> API
  mod --> API
  WEB -- /api --> API
```

### Контейнеры

```mermaid
flowchart LR
  U((пользователь)) -->|:8080| web[web · nginx + React]
  web -->|/api прокси| api[api · uvicorn]
  db[db · миграции, выходит] -->|схема готова| api
  api --- vol[(том expim-db · SQLite)]
  db --- vol
  subgraph tests[тесты · без сети]
    pytest[pytest частей]
    webtest[tsc + vitest]
    check[check: карта, трассировка, сетка, порчи]
  end
```

| Часть | Отвечает за | Не знает про |
|---|---|---|
| `gateways` | площадка → факты единой модели; мок отвечает как API | модули, HTTP API системы |
| `core` | общие данные, хранилище за интерфейсом, шина событий, реестр | конкретные модули |
| `modules/<id>` | свой расчёт (чистые функции), контроллер, сигналы | другие модули (кроме `depends` в манифесте) |
| `api` | сборка: общие маршруты + модули из реестра | расчёты |
| `web` | страница на модуль, типы ответов | базу, шлюзы |
| `db` | схема и миграции | код |

### Как модуль сообщает о событии

```mermaid
sequenceDiagram
  participant M as модуль (catalog / inventory / efficiency)
  participant B as шина событий (core)
  participant S as хранилище
  participant A as automation
  M->>B: emit(вид, ключ, данные)
  B->>S: add_event — один раз по ключу
  alt новое событие
    B->>A: on_event
    A->>S: open_topic? — нет открытой задачи по теме
    A->>S: add_task(роль, заголовок по шаблону)
  else повтор
    B-->>M: None — подписчики не будятся
  end
```

---

## 2. Бизнес

### Роли и процесс «новый товар»

Пример директора: новый товар → аналитику «следить», продажнику «выложить»; от аналитика → закупщику «докупить»,
продажнику «поменять SEO».

```mermaid
flowchart TD
  NP([Заведён новый товар]) --> A1[Аналитик: следить за продажами, маржой, остатком]
  NP --> S1[Продажник: выложить на площадки, где нет карточки]
  A1 -->|итог «докупить»| B1[Закупщик: докупить N шт]
  A1 -->|итог «поменять SEO»| S2[Продажник: поменять SEO карточки]
  A1 -->|итог «ничего»| E([конец])
```

### Сигналы из данных

```mermaid
flowchart TD
  INV["Склад: дней запаса < 14"] --> A2[Аналитик: кончается — докупить?]
  OVR["Склад: запас > 90 дней или нет продаж"] --> A3[Аналитик: залежался]
  LOSS["Эффективность: маржа < 0"] --> A4[Аналитик: убыток — разобрать]
  A2 -->|докупить| B2[Закупщик: докупить до 45 дней запаса]
  A3 -->|поменять SEO| S3[Продажник: SEO]
  A4 -->|поменять SEO| S3
  A4 -->|не докупать| E2([конец])
```

### Задача

```mermaid
stateDiagram-v2
  [*] --> open: событие по правилу
  open --> done: итог из вариантов (или «готово»)
  done --> [*]
  state "новые задачи" as follow
  done --> follow: правило task.done + итог
  note right of open: одна открытая задача на тему (правило + товар + площадка)
```

| Роль | Получает задачи | Закрывает итогом | Что дальше |
|---|---|---|---|
| Аналитик | новый товар, кончается, залежался, убыток | докупить · поменять SEO · не докупать · ничего | закупщику или продажнику |
| Продажник | выложить новый товар, поменять SEO | готово | — |
| Закупщик | докупить (кол-во от склада, заметка аналитика) | готово | позже — заказ поставщику (модуль purchasing) |

### Направления задания → модули

```mermaid
flowchart LR
  z1[закупки и поступления] --> purchasing:::plan
  z2[складской и товарный учёт] --> inventory:::done
  z3[продажи на маркетплейсах] --> sales:::plan
  z4[финансовая и управленческая отчётность] --> finance:::plan
  z5[аналитика эффективности товаров] --> product_efficiency:::done
  z6[автоматизация бизнес-процессов] --> automation:::done
  z7[ИИ-ассистенты и агенты] --> assistant:::plan
  extra[нужны сверх задания] --> catalog:::done & supply:::plan & ads:::plan & pricing:::plan & access:::plan
  classDef done fill:#d8f5d0,stroke:#3a3
  classDef plan fill:#eee,stroke:#999
```

Зелёным — есть, серым — в плане; порядок — [bsa/karta/moduli.edn](../bsa/karta/moduli.edn).

---

## 3. Аналитика

### Данные: откуда и куда

```mermaid
flowchart LR
  subgraph Ozon
    o1[product/list, info/list] --> L
    o2[finance/transaction/list] --> F
    o3[analytics/stock_on_warehouses] --> F
  end
  subgraph WB
    w1[content cards/list] --> L
    w2[reportDetailByPeriod] --> F
    w3[supplier/stocks] --> F
  end
  pur[закупки CSV] --> F
  L[(Listing: карточки)] --> R{resolve: артикул площадки → наш товар}
  F[(Fact: sale, return, commission, logistics, purchase, stock)] --> R
  R --> EFF[Эффективность]
  R --> INV[Склад]
```

### Общие данные

```mermaid
erDiagram
  PRODUCT ||--o{ LISTING : "карточки на площадках"
  PRODUCT ||--o{ FACT : "факты по товару"
  LISTING }o--|| MARKETPLACE : "ozon, wb"
  FACT }o--o| MARKETPLACE : "у закупки — нет"
  EVENT ||--o{ TASK : "порождает"
  TASK ||--o{ TASK : "итог → следующие"
  PRODUCT {
    string sku PK
    string name
  }
  LISTING {
    string mp PK
    string mp_id PK
    string article
    string sku
    json barcodes
  }
  FACT {
    date day
    string kind
    string sku
    int qty
    float amount
    string mp
    string warehouse
    string source UK
  }
  EVENT {
    int id PK
    string kind
    string key UK
    json payload
  }
  TASK {
    int id PK
    string role
    string topic
    string title
    json results
    string status
    string result
  }
```

### Показатели

| Показатель | Формула | Модуль |
|---|---|---|
| Выручка | Σ продажи − Σ возвраты | эффективность |
| Себестоимость единицы | Σ закупка ₽ / Σ закупка шт (средневзвешенная) | эффективность, склад |
| Маржа | выручка − комиссия − логистика − себестоимость × (продано − возвращено) | эффективность |
| Маржа % · ROI | маржа / выручка · маржа / себестоимость проданного | эффективность |
| Статус товара | нет себестоимости · убыток (< 0) · низкая маржа (< 10 %) · норма | эффективность |
| Остаток | Σ по складам последнего снимка | склад |
| Скорость продаж | (продажи − возвраты) за 14 дней / 14 | склад |
| Дней запаса | остаток / скорость | склад |
| Статус запаса | нет в наличии · кончается (< 14 дн) · залежался (> 90 дн или нет продаж) · норма | склад |
| Докупить | ⌈скорость × 45 − остаток⌉ | склад → задача закупщику |
| Себестоимость остатка | остаток × себестоимость единицы | склад |

### Как показатель становится действием

```mermaid
flowchart LR
  calc[расчёт модуля<br/>чистые функции] --> sig[сигнал<br/>signals.py] --> ev((событие)) --> rule[правило<br/>rules.json] --> task[задача роли] --> res{итог} --> rule
  calc --> ui[страница модуля] & csv[CSV для Google Таблиц] & why[«почему так»<br/>правила или Claude]
```
