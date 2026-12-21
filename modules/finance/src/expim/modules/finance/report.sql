-- Прибыль по товару и площадке за период.
-- Выручка и расходы — из текущих версий фактов (facts_current), себестоимость — из FIFO-распределения (fifo_allocations).
-- Артикул площадки приводится к нашему товару через карточки (listings). Параметры: :day_from, :day_to (ГГГГ-ММ-ДД), :mp (NULL — все).
WITH cur AS (
  SELECT f.kind, f.qty, f.amount, f.mp,
         COALESCE((SELECT l.sku FROM listings l WHERE l.mp = f.mp AND l.article = f.sku LIMIT 1), f.sku) AS sku
  FROM facts_current f
  WHERE f.kind IN ('sale', 'return', 'commission', 'logistics', 'ads')
    AND f.day BETWEEN :day_from AND :day_to
    AND (:mp IS NULL OR f.mp = :mp)
), ops AS (
  SELECT sku, mp,
         SUM(CASE kind WHEN 'sale' THEN qty WHEN 'return' THEN -qty ELSE 0 END)       AS qty,
         SUM(CASE kind WHEN 'sale' THEN amount WHEN 'return' THEN -amount ELSE 0 END) AS revenue,
         SUM(CASE kind WHEN 'commission' THEN amount ELSE 0 END)                      AS commission,
         SUM(CASE kind WHEN 'logistics' THEN amount ELSE 0 END)                       AS logistics,
         SUM(CASE kind WHEN 'ads' THEN amount ELSE 0 END)                             AS ads
  FROM cur GROUP BY sku, mp
), cogs AS (
  SELECT sku, mp, SUM(cost) AS cogs, SUM(CASE WHEN lot_source IS NULL THEN qty ELSE 0 END) AS short_qty
  FROM fifo_allocations
  WHERE sale_day BETWEEN :day_from AND :day_to AND (:mp IS NULL OR mp = :mp)
  GROUP BY sku, mp
)
SELECT o.sku, COALESCE(p.name, o.sku) AS name, o.mp, o.qty, o.revenue,
       COALESCE(c.cogs, 0) AS cogs, o.commission, o.logistics, o.ads,
       o.commission + o.logistics + o.ads AS expenses,
       o.revenue - COALESCE(c.cogs, 0) - o.commission - o.logistics - o.ads AS profit,
       COALESCE(c.short_qty, 0) AS short_qty
FROM ops o
LEFT JOIN cogs c ON c.sku = o.sku AND c.mp = o.mp
LEFT JOIN products p ON p.sku = o.sku
ORDER BY profit DESC, o.sku, o.mp;
