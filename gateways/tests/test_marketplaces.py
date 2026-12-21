"""Шлюзы Ozon и WB на мок-серверах: тот же разбор и листание, что в бою; без сети."""
from datetime import date

import pytest

from expim.gateways.mock import OzonMock, WbMock
from expim.gateways.ozon import OzonGateway
from expim.gateways.registry import gateways
from expim.gateways.sync import sync
from expim.gateways.wb import WbGateway

NOV = date(2026, 11, 1), date(2026, 11, 30)


def test_ozon_pages_and_maps_offer_id():
    srv = OzonMock.load("ozon")
    gw = OzonGateway(srv, page_size=4)
    ls = gw.listings()
    assert {x.article for x in ls} >= {"KET-01", "MAT-20"} and srv.calls.count("/v3/product/list") == 2
    res = gw.pull(*NOV, ls)
    assert srv.calls.count("/v3/finance/transaction/list") > 10, "листание страниц"
    assert {f.sku for f in res.facts} <= {x.article for x in ls}, "Ozon sku площадки → артикул продавца"
    assert {f.kind for f in res.facts} == {"sale", "return", "commission", "logistics"}
    assert res.unknown_ops == {"OperationMarketplaceServiceStorage": 4}, "хранение не теряется молча"


def test_ozon_unknown_item_is_reported():
    gw = OzonGateway(OzonMock.load("ozon"))
    res = gw.pull(*NOV, [])  # карточек нет — нельзя сопоставить
    assert res.unknown_items and all(f.sku.startswith("ozon:") for f in res.facts)


def test_wb_pages_by_rrdid_and_commission_from_payout():
    srv = WbMock.load("wb")
    gw = WbGateway(srv, limit=50)
    ls = gw.listings()
    assert {x.article for x in ls} >= {"LMP12"} and "CUP-07" not in {x.article for x in ls}
    res = gw.pull(*NOV, ls)
    assert srv.calls.count("/api/v5/supplier/reportDetailByPeriod") > 3
    sale = next(f for f in res.facts if f.kind == "sale")
    fee = next(f for f in res.facts if f.source == sale.source + "#commission")
    row = next(r for r in srv.data["report"] if f"wb:rrd:{r['rrd_id']}" == sale.source)
    assert fee.amount == round(row["retail_amount"] - row["ppvz_for_pay"], 2)


def test_period_filter():
    gw = WbGateway(WbMock.load("wb"))
    res = gw.pull(date(2026, 11, 1), date(2026, 11, 3), gw.listings())
    assert res.facts and max(f.day for f in res.facts) <= date(2026, 11, 3)


def test_sync_twice_adds_nothing(store):
    gws = gateways("mock")
    first = sync(store, gws, *NOV)
    assert first["ozon"]["new_facts"] > 0 and first["wb"]["new_facts"] > 0
    again = sync(store, gws, *NOV)
    assert again["ozon"]["new_facts"] == again["wb"]["new_facts"] == 0


def test_live_needs_keys_and_mode_checked(monkeypatch):
    for k in ("OZON_CLIENT_ID", "OZON_API_KEY", "WB_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(RuntimeError, match="OZON_CLIENT_ID"):
        gateways("live")
    with pytest.raises(ValueError, match="mock или live"):
        gateways("prod")


def test_stocks_by_warehouse_mapped_to_article():
    for gw in (OzonGateway(OzonMock.load("ozon"), page_size=5), WbGateway(WbMock.load("wb"))):
        res = gw.stocks(date(2026, 11, 30), gw.listings())
        assert res.facts and {f.kind for f in res.facts} == {"stock"} and all(f.warehouse for f in res.facts)
        assert "KET-01" in {f.sku for f in res.facts}
