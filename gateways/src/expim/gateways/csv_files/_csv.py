import csv
from datetime import date, datetime
from pathlib import Path


def rows(path: str | Path):
    """Строки CSV со своим номером (для source). Разделитель — ; или , (как выгружают площадки)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    dialect = ";" if text.splitlines()[0].count(";") > text.splitlines()[0].count(",") else ","
    for i, row in enumerate(csv.DictReader(text.splitlines(), delimiter=dialect), start=2):
        yield i, {k.strip(): (v or "").strip() for k, v in row.items()}


def num(s: str) -> float:
    return float(s.replace(" ", "").replace(",", ".")) if s else 0.0


def day(s: str) -> date:
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"дата не разобрана: {s!r}")


def need(row: dict, cols: list[str], where: str) -> None:
    miss = [c for c in cols if c not in row]
    if miss:
        raise ValueError(f"{where}: нет колонок {miss}")
