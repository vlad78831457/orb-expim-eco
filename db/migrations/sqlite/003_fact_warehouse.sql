-- Расширение (expand): у факта появляется склад — для остатков (вид stock). Старые факты — без склада, модули не меняются.
ALTER TABLE facts ADD COLUMN warehouse TEXT;
