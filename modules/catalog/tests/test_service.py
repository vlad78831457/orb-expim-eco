from datetime import date

from expim.core.contracts import Fact, Listing
from expim.modules.catalog import service

LS = [Listing("ozon", "1", "LMP-12", "Лампа", ("46",)), Listing("wb", "2", "LMP12", "Лампа", ("46",)),
      Listing("ozon", "3", "CUP-07", "Кружка", ("47",))]


def test_issue_suggests_link_by_barcode():
    iss = service.issues(LS, purchased={"LMP-12", "CUP-07"})
    nl = next(i for i in iss if i["kind"] == "не связана")
    assert (nl["article"], nl["suggest"]) == ("LMP12", "LMP-12") and "штрихкод" in nl["why"]
    assert any(i["kind"] == "нет на площадке" and i["sku"] == "CUP-07" for i in iss)


def test_no_suggestion_without_shared_barcode():
    iss = service.issues([Listing("wb", "9", "X", "x", ("99",))], purchased={"A"})
    assert iss[0]["suggest"] is None


def test_resolve_maps_marketplace_article_not_purchases():
    facts = [Fact(date(2026, 11, 1), "sale", "LMP12", 1, 10, "wb", "s"),
             Fact(date(2026, 11, 1), "purchase", "LMP12", 1, 10, None, "p")]
    out = service.resolve(facts, {("wb", "LMP12"): "LMP-12"})
    assert [f.sku for f in out] == ["LMP-12", "LMP12"]


def test_overview_shows_missing_marketplace():
    rows = {r["sku"]: r for r in service.overview(LS, {"CUP-07": "Кружка"})}
    assert rows["CUP-07"]["missing_on"] == ["wb"]
