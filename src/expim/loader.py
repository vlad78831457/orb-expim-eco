"""Загрузка источников в журнал. Тип источника — по имени файла: ozon*.csv, wb*.csv, purchases*.csv."""
from pathlib import Path

from .adapters import REGISTRY
from .ledger import Ledger


def kind_of(path: Path) -> str:
    for k in REGISTRY:
        if path.name.startswith(k):
            return k
    raise ValueError(f"{path.name}: не знаю источник — имя начинается с {sorted(REGISTRY)}")


def load_file(ledger: Ledger, path: str | Path) -> int:
    path = Path(path)
    facts, products = REGISTRY[kind_of(path)](path)
    ledger.upsert_products(products)
    return ledger.append(facts)


def load_dir(ledger: Ledger, folder: str | Path) -> dict[str, int]:
    return {p.name: load_file(ledger, p) for p in sorted(Path(folder).glob("*.csv"))}
