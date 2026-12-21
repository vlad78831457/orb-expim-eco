import pytest

from conftest import DEMO
from expim.adapters import ozon, purchases, wb
from expim.ledger import Ledger
from expim.loader import load_dir, load_file


def test_demo_sources_map_to_one_model():
    o, _ = ozon.read(DEMO / "ozon-2026-11.csv")
    w, _ = wb.read(DEMO / "wb-2026-11.csv")
    p, _ = purchases.read(DEMO / "purchases.csv")
    assert {x.mp for x in o} == {"ozon"} and {x.mp for x in w} == {"wb"} and {x.mp for x in p} == {None}
    assert {x.kind for x in o + w} >= {"sale", "return", "commission", "logistics"}


def test_reimport_is_noop():
    led = Ledger()
    first = load_dir(led, DEMO)
    assert all(n > 0 for n in first.values())
    assert set(load_dir(led, DEMO).values()) == {0}


def test_unknown_operation_rejected(tmp_path):
    bad = tmp_path / "ozon-bad.csv"
    bad.write_text("Дата;Артикул;Наименование;Тип операции;Количество;Сумма;Комиссия;Логистика\n"
                   "01.11.2026;A;x;Подарок;1;10;0;0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="тип операции"):
        load_file(Ledger(), bad)


def test_missing_column_rejected(tmp_path):
    bad = tmp_path / "wb-bad.csv"
    bad.write_text("Дата продажи;Артикул поставщика\n2026-11-01;A\n", encoding="utf-8")
    with pytest.raises(ValueError, match="нет колонок"):
        load_file(Ledger(), bad)


def test_unknown_source_rejected(tmp_path):
    bad = tmp_path / "avito.csv"
    bad.write_text("a\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="не знаю источник"):
        load_file(Ledger(), bad)
