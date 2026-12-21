-- Данные площадок меняются задним числом: у факта появляется версия. Повтор с тем же содержанием не пишется,
-- с другим — новая версия; действует последняя (представление facts_current). История не теряется.
-- Перестройка таблицы: в SQLite нельзя снять UNIQUE(source) — переносим в facts_new с UNIQUE(source, version).
CREATE TABLE facts_new (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL, kind TEXT NOT NULL, sku TEXT NOT NULL,
  qty INTEGER NOT NULL, amount REAL NOT NULL, mp TEXT, source TEXT NOT NULL, warehouse TEXT,
  version INTEGER NOT NULL DEFAULT 1,
  recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (source, version)
);
INSERT INTO facts_new(id, day, kind, sku, qty, amount, mp, source, warehouse)
  SELECT id, day, kind, sku, qty, amount, mp, source, warehouse FROM facts;
DROP TABLE facts;
ALTER TABLE facts_new RENAME TO facts;
CREATE INDEX facts_sku_day ON facts(sku, day);
CREATE INDEX facts_source ON facts(source, version);
CREATE TRIGGER facts_append_only_u BEFORE UPDATE ON facts BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
CREATE TRIGGER facts_append_only_d BEFORE DELETE ON facts BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
CREATE VIEW facts_current AS
  SELECT f.* FROM facts f WHERE f.version = (SELECT max(g.version) FROM facts g WHERE g.source = f.source);

-- FIFO: какая партия ушла в какую продажу. Пересчитывается целиком при изменении данных (finance), читается SQL-отчётом.
CREATE TABLE fifo_allocations (
  sale_source TEXT NOT NULL, sale_day TEXT NOT NULL, sku TEXT NOT NULL, mp TEXT,
  lot_source TEXT, lot_day TEXT, qty INTEGER NOT NULL, unit_cost REAL, cost REAL
);
CREATE INDEX fifo_sale ON fifo_allocations(sale_source);
