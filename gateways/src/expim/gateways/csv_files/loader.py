"""Загрузка источников в журнал. Тип источника — по имени файла: ozon*.csv, wb*.csv, purchases*.csv."""
from pathlib import Path

from expim.core.storage import Storage

from . import REGISTRY


def kind_of(path: Path) -> str:
    for k in REGISTRY:
        if path.name.startswith(k):
            return k
    raise ValueError(f"{path.name}: не знаю источник — имя начинается с {sorted(REGISTRY)}")


def load_file(store: Storage, path: str | Path) -> int:
    path = Path(path)
    facts, products = REGISTRY[kind_of(path)](path)
    store.upsert_products(products)
    return store.append(facts)


def load_dir(store: Storage, folder: str | Path) -> dict[str, int]:
    return {p.name: load_file(store, p) for p in sorted(Path(folder).glob("*.csv"))}
