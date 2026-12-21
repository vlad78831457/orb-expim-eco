import pytest

from conftest import FIXTURES
from expim.gateways.csv_files import ozon, purchases, wb
from expim.gateways.csv_files.loader import load_file


def test_csv_sources_map_to_one_model():
    o, _ = ozon.read(FIXTURES / "ozon-2026-11.csv")
    w, _ = wb.read(FIXTURES / "wb-2026-11.csv")
    p, _ = purchases.read(FIXTURES / "demo" / "purchases.csv")
    assert {x.mp for x in o} == {"ozon"} and {x.mp for x in w} == {"wb"} and {x.mp for x in p} == {None}
    assert {x.kind for x in o + w} >= {"sale", "return", "commission", "logistics"}


def test_reimport_is_noop(store):
    assert load_file(store, FIXTURES / "ozon-2026-11.csv") > 0
    assert load_file(store, FIXTURES / "ozon-2026-11.csv") == 0


@pytest.mark.parametrize("name, text, msg", [
    ("ozon-bad.csv", "Дата;Артикул;Наименование;Тип операции;Количество;Сумма;Комиссия;Логистика\n01.11.2026;A;x;Подарок;1;10;0;0\n", "тип операции"),
    ("wb-bad.csv", "Дата продажи;Артикул поставщика\n2026-11-01;A\n", "нет колонок"),
    ("avito.csv", "a\n1\n", "не знаю источник"),
])
def test_bad_csv_rejected_with_place(store, tmp_path, name, text, msg):
    bad = tmp_path / name
    bad.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=msg):
        load_file(store, bad)
