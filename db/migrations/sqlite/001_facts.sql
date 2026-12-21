-- Журнал фактов (core): только дописывание; source — откуда факт, повтор не пишется.
CREATE TABLE facts (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL, kind TEXT NOT NULL, sku TEXT NOT NULL,
  qty INTEGER NOT NULL, amount REAL NOT NULL, mp TEXT, source TEXT NOT NULL UNIQUE
);
CREATE INDEX facts_sku_day ON facts(sku, day);
CREATE TRIGGER facts_append_only_u BEFORE UPDATE ON facts BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
CREATE TRIGGER facts_append_only_d BEFORE DELETE ON facts BEGIN SELECT RAISE(ABORT, 'журнал фактов только дописывается'); END;
