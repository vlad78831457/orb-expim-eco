"""Синхронизация: шлюзы → хранилище. Сначала карточки (справочник), потом операции — их артикулы берутся из карточек."""
from datetime import date

from expim.core.contracts import Product
from expim.core.storage import Storage


def sync(store: Storage, gws: dict, day_from: date, day_to: date) -> dict:
    report = {}
    for mp, gw in gws.items():
        listings = gw.listings()
        store.upsert_listings(listings)
        store.upsert_products([Product(x.sku, x.title) for x in listings if x.sku not in store.products()])
        pulled = gw.pull(day_from, day_to, store.listings(mp))
        report[mp] = {"listings": len(listings), "new_facts": store.append(pulled.facts),
                      "skipped_operations": pulled.unknown_ops, "unknown_items": sorted(pulled.unknown_items)}
    return report
