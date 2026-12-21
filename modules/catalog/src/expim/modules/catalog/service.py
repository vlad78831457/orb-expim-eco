"""Каталог: чистые функции над карточками. Наш товар = sku; у него карточки на площадках."""
from collections import defaultdict
from dataclasses import replace

from expim.core.contracts import MARKETPLACES, Fact, Listing


def overview(listings: list[Listing], names: dict[str, str]) -> list[dict]:
    by_sku = defaultdict(list)
    for x in listings:
        by_sku[x.sku].append(x)
    out = []
    for sku in sorted(set(by_sku) | set(names)):
        ls = by_sku.get(sku, [])
        out.append({"sku": sku, "name": names.get(sku) or (ls[0].title if ls else ""),
                     "listings": {mp: [{"mp_id": x.mp_id, "article": x.article, "barcodes": list(x.barcodes)}
                                       for x in ls if x.mp == mp] for mp in MARKETPLACES},
                     "missing_on": [mp for mp in MARKETPLACES if not any(x.mp == mp for x in ls)]})
    return out


def issues(listings: list[Listing], purchased: set[str]) -> list[dict]:
    """Что мешает сквозному учёту: карточка не связана с закупаемым товаром (предложить связь по штрихкоду);
    товар есть не на всех площадках (информация)."""
    by_barcode = defaultdict(set)
    for x in listings:
        for b in x.barcodes:
            if x.sku in purchased:
                by_barcode[b].add(x.sku)
    out = []
    for x in listings:
        if x.sku not in purchased:
            cand = sorted({s for b in x.barcodes for s in by_barcode[b]})
            out.append({"kind": "не связана", "mp": x.mp, "mp_id": x.mp_id, "article": x.article,
                        "text": f"{x.mp}: карточка {x.article} не связана с закупаемым товаром — нет себестоимости",
                        "suggest": cand[0] if len(cand) == 1 else None,
                        "why": f"тот же штрихкод, что у {cand[0]}" if len(cand) == 1 else None})
    on = defaultdict(set)
    for x in listings:
        on[x.sku].add(x.mp)
    for sku in sorted(purchased):
        missing = [mp for mp in MARKETPLACES if mp not in on.get(sku, set())]
        if missing:
            out.append({"kind": "нет на площадке", "sku": sku, "missing_on": missing,
                        "text": f"{sku}: нет карточки на {', '.join(missing)}", "suggest": None, "why": None})
    return out


def resolve(facts: list[Fact], aliases: dict[tuple[str, str], str]) -> list[Fact]:
    """Факты по артикулу площадки → по нашему товару. Журнал не меняется: связь применяется при чтении,
    поэтому новая связь сразу исправляет и прошлые отчёты."""
    if not aliases:
        return facts
    return [replace(f, sku=aliases.get((f.mp, f.sku), f.sku)) if f.mp else f for f in facts]
