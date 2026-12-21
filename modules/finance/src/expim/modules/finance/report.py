"""Финансы: сборка сводки и расшифровок. FIFO — core/fifo.py, итоги по товару и площадке — SQL (report.sql)."""
from collections import defaultdict
from datetime import date
from importlib import resources

from expim.core import fifo
from expim.core.contracts import Fact
from expim.modules.catalog.service import resolve

SQL = resources.files(__package__).joinpath("report.sql").read_text(encoding="utf-8")
EXPENSES = {"commission": "комиссия", "logistics": "логистика", "ads": "реклама"}
MONEY = ("revenue", "cogs", "commission", "logistics", "ads", "expenses", "profit")


def pct(part: float, whole: float) -> float | None:
    return round(100 * part / whole, 1) if whole else None


def recompute(store) -> tuple[list[Fact], fifo.Result]:
    """FIFO по всей истории → таблица fifo_allocations (её читает SQL-отчёт)."""
    facts = resolve(store.facts(), store.aliases())
    res = fifo.run(facts)
    store.replace_allocations([a.row() for a in res.allocs])
    return facts, res


def summary(store, day_from: date | None, day_to: date | None, mp: str | None) -> dict:
    facts, res = recompute(store)
    rows = store.sql(SQL, {"day_from": str(day_from or "0001-01-01"), "day_to": str(day_to or "9999-12-31"), "mp": mp})
    for r in rows:
        r["margin_pct"] = pct(r["profit"], r["revenue"])
        for k in MONEY:
            r[k] = round(r[k], 2)
    total = {k: round(sum(r[k] for r in rows), 2) for k in MONEY}
    total["margin_pct"] = pct(total["profit"], total["revenue"])
    by = lambda key: [{key: k, **{m: round(sum(r[m] for r in rs), 2) for m in MONEY},
                       "margin_pct": pct(sum(r["profit"] for r in rs), sum(r["revenue"] for r in rs))}
                      for k, rs in sorted(group(rows, key).items())]
    stock = fifo.run(facts, upto=day_to).stock()
    names = store.products()
    lots = [{"sku": x.sku, "name": names.get(x.sku, x.sku), "lot": x.source, "day": x.day.isoformat(), "left": x.left,
             "unit_cost": x.unit_cost, "value": round(x.left * x.unit_cost, 2)} for x in stock]
    total["stock_value"] = round(sum(x["value"] for x in lots), 2)
    return {"period": {"from": day_from and str(day_from), "to": day_to and str(day_to), "mp": mp},
            "total": total, "rows": rows, "by_product": by("sku"), "by_mp": by("mp"),
            "expenses": [{"kind": k, "name": n, "amount": total[k], "share_pct": pct(total[k], total["expenses"])}
                         for k, n in EXPENSES.items()],
            "stock": lots, "problems": res.problems}


def group(rows: list[dict], key: str) -> dict:
    out = defaultdict(list)
    for r in rows:
        out[r[key]].append(r)
    return out


def detail(store, sku: str | None, mp: str | None, day_from: date | None, day_to: date | None) -> dict:
    """Из каких операций сложились цифры: продажи и возвраты, FIFO (продажа ← партия), расходы — с источниками."""
    facts, res = recompute(store)
    inside = lambda d: (not day_from or d >= day_from) and (not day_to or d <= day_to)
    pick = lambda s, m: (not sku or s == sku) and (not mp or m == mp)
    ops = [f for f in facts if f.kind in ("sale", "return", *EXPENSES) and inside(f.day) and pick(f.sku, f.mp)]
    alloc = [a.row() for a in res.allocs if inside(a.sale_day) and pick(a.sku, a.mp)]
    row = lambda f: {"day": f.day.isoformat(), "kind": f.kind, "sku": f.sku, "mp": f.mp, "qty": f.qty, "amount": f.amount,
                     "source": f.source, "versions": len(store.versions(f.source))}
    sales = [row(f) for f in ops if f.kind in ("sale", "return")]
    expenses = [row(f) for f in ops if f.kind in EXPENSES]
    revenue = sum(f.amount if f.kind == "sale" else -f.amount for f in ops if f.kind in ("sale", "return"))
    cogs = sum(a["cost"] or 0 for a in alloc)
    exp = sum(f.amount for f in ops if f.kind in EXPENSES)
    return {"filter": {"sku": sku, "mp": mp, "from": day_from and str(day_from), "to": day_to and str(day_to)},
            "sales": sales, "fifo": alloc, "expenses": expenses,
            "formula": {"revenue": round(revenue, 2), "cogs": round(cogs, 2), "expenses": round(exp, 2),
                        "profit": round(revenue - cogs - exp, 2),
                        "text": f"прибыль = выручка {revenue:,.2f} − себестоимость FIFO {cogs:,.2f} − расходы {exp:,.2f}".replace(",", " ")}}


def operations(store, day_from: date | None, day_to: date | None) -> dict:
    names = store.products()
    out = defaultdict(list)
    for f in store.facts(None, day_from, day_to):
        if f.kind == "purchase" and day_from and f.day < day_from:
            continue
        kind = {"purchase": "receipts", "sale": "sales", "return": "sales"}.get(f.kind, "expenses" if f.kind in EXPENSES else None)
        if kind:
            out[kind].append({"day": f.day.isoformat(), "kind": f.kind, "sku": f.sku, "name": names.get(f.sku, f.sku), "mp": f.mp,
                              "qty": f.qty, "amount": f.amount, "price": round(f.amount / f.qty, 2) if f.qty else None, "source": f.source})
    return {k: out.get(k, []) for k in ("receipts", "sales", "expenses")}
