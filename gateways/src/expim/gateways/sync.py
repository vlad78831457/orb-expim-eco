"""Синхронизация: шлюзы → хранилище. Сначала карточки (справочник), потом операции и остатки на конец периода —
их артикулы берутся из карточек."""
from datetime import date

from expim.core.contracts import Product
from expim.core.storage import Storage


def sync(store: Storage, gws: dict, day_from: date, day_to: date) -> dict:
    report = {}
    for mp, gw in gws.items():
        listings = gw.listings()
        store.upsert_listings(listings)
        store.upsert_products([Product(x.sku, x.title) for x in listings if x.sku not in store.products()])
        listed = store.listings(mp)
        pulled = gw.pull(day_from, day_to, listed)
        stock = gw.stocks(day_to, listed)
        report[mp] = {"listings": len(listings), "new_facts": store.append(pulled.facts), "stock_rows": store.append(stock.facts),
                      "skipped_operations": pulled.unknown_ops, "unknown_items": sorted(pulled.unknown_items)}
    return report
