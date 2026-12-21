-- Справочник товаров (core, ведёт модуль catalog): наш артикул и карточки площадок.
CREATE TABLE products (sku TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE listings (
  mp TEXT NOT NULL, mp_id TEXT NOT NULL, article TEXT NOT NULL, title TEXT NOT NULL, barcodes TEXT NOT NULL DEFAULT '[]',
  sku TEXT NOT NULL,  -- наш товар; = article, пока catalog не связал иначе
  PRIMARY KEY (mp, mp_id)
);
CREATE INDEX listings_article ON listings(article);
