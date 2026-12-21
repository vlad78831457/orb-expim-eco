"""Тестовые данные задания (JSON, как упрощённые ответы API): товары с id площадок, поступления, продажи, расходы.
Продажа и расход ссылаются на id площадки (у одного товара на Ozon и WB они разные) — товар находится через карточки.
Расходы «относятся к указанным продажам»: день расхода = день продажи этого товара на этой площадке."""
import json
from datetime import date
from pathlib import Path

from expim.core.contracts import MARKETPLACES, Fact, Listing, Product


def _load(folder: Path, name: str) -> list[dict]:
    return json.loads((folder / name).read_text(encoding="utf-8"))


def read(folder: str | Path) -> tuple[list[Product], list[Listing], list[Fact]]:
    folder = Path(folder)
    products, listings = [], []
    for p in _load(folder, "products.json"):
        products.append(Product(p["sku"], p["name"]))
        listings += [Listing(mp, str(p[f"{mp}_id"]), p["sku"], p["name"]) for mp in MARKETPLACES if p.get(f"{mp}_id")]
    by_id = {(x.mp, x.mp_id): x.sku for x in listings}

    def sku(mp, mp_id, where):
        if (mp, str(mp_id)) not in by_id:
            raise ValueError(f"{where}: нет товара с id {mp_id} на {mp}")
        return by_id[(mp, str(mp_id))]

    facts, sale_day = [], {}
    for i, r in enumerate(_load(folder, "receipts.json"), 1):
        facts.append(Fact(date.fromisoformat(r["date"]), "purchase", r["sku"], r["qty"], r["qty"] * r["price"], None, f"zadanie:receipt:{i}"))
    for r in _load(folder, "sales.json"):
        s = sku(r["mp"], r["mp_id"], f"продажа {r['id']}")
        d = date.fromisoformat(r["date"])
        sale_day.setdefault((r["mp"], s), d)
        facts.append(Fact(d, "sale", s, r["qty"], r["qty"] * r["price"], r["mp"], f"zadanie:sale:{r['id']}"))
    for i, r in enumerate(_load(folder, "expenses.json"), 1):
        s = sku(r["mp"], r["mp_id"], f"расход {i}")
        if (r["mp"], s) not in sale_day:
            raise ValueError(f"расход {i}: нет продажи {s} на {r['mp']} — не к чему отнести")
        for kind in ("commission", "logistics", "ads"):
            if r.get(kind):
                facts.append(Fact(sale_day[(r["mp"], s)], kind, s, 0, r[kind], r["mp"], f"zadanie:expense:{i}#{kind}"))
    return products, listings, facts
