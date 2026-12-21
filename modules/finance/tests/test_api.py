"""Финансы на данных задания: цифры сверены вручную (Ozon А 650, WB А 200, Ozon Б 760; остаток 2 800)."""


def by(rows, *keys):
    return {tuple(r[k] for k in keys): r for r in rows}


def test_task_numbers(zclient):
    s = zclient.get("/api/finance/summary").json()
    t = s["total"]
    assert (t["revenue"], t["cogs"], t["expenses"], t["profit"], t["margin_pct"]) == (6900, 4000, 1290, 1610, 23.3)
    rows = by(s["rows"], "sku", "mp")
    assert {k: r["profit"] for k, r in rows.items()} == {("A", "ozon"): 650, ("A", "wb"): 200, ("B", "ozon"): 760}
    assert rows[("A", "ozon")]["cogs"] == 1800 and rows[("A", "ozon")]["name"] == "Товар А"
    assert t["stock_value"] == 2800 and {(x["sku"], x["left"]) for x in s["stock"]} == {("A", 1), ("B", 3)}
    assert {e["kind"]: e["amount"] for e in s["expenses"]} == {"commission": 690, "logistics": 270, "ads": 330}
    assert by(s["by_mp"], "mp")[("ozon",)]["profit"] == 1410 and by(s["by_product"], "sku")[("A",)]["profit"] == 850


def test_new_sale_and_receipt_recalculate(zclient):
    r = zclient.post("/api/finance/sales", json={"day": "2026-12-08", "mp": "wb", "sku": "B", "qty": 1, "price": 1300,
                                                 "commission": 130, "logistics": 60})
    assert r.status_code == 201 and r.json()["profit"] == 1610 + 1300 - 600 - 190
    assert r.json()["stock_value"] == 2800 - 600
    back = zclient.post("/api/finance/receipts", json={"day": "2026-12-02", "sku": "A", "qty": 2, "price": 500})
    assert back.json()["cogs"] == 4600 - 500 - 500, "поступление задним числом 02.12 по 500: вторая штука Ozon и штука WB — из неё"


def test_detail_shows_operations_and_lots(zclient):
    d = zclient.get("/api/finance/detail?sku=A&mp=ozon").json()
    assert [(x["lot_day"], x["qty"], x["unit_cost"]) for x in d["fifo"]] == [("2026-12-01", 1, 800), ("2026-12-03", 1, 1000)]
    assert d["formula"]["profit"] == 650 and len(d["expenses"]) == 3 and d["sales"][0]["source"] == "zadanie:sale:S-1"


def test_period_and_mp_filters(zclient):
    s = zclient.get("/api/finance/summary?from=2026-12-06&to=2026-12-07").json()
    assert {(r["sku"], r["mp"]) for r in s["rows"]} == {("A", "wb"), ("B", "ozon")}
    assert s["total"]["stock_value"] == 2800, "остаток — на конец периода"
    assert zclient.get("/api/finance/summary?to=2026-12-04").json()["total"]["stock_value"] == 800 + 3000 + 3000
    assert {r["mp"] for r in zclient.get("/api/finance/summary?mp=wb").json()["rows"]} == {"wb"}


def test_sql_report_matches_python_and_is_published(zclient):
    sql_rows = by(zclient.get("/api/finance/summary").json()["rows"], "sku", "mp")
    py_rows = by(zclient.get("/api/products/efficiency").json()["rows"], "sku", "mp")
    assert {k: r["profit"] for k, r in sql_rows.items()} == {k: r["margin"] for k, r in py_rows.items()}, "SQL = расчёт в коде"
    assert "fifo_allocations" in zclient.get("/api/finance/report.sql").text


def test_bad_input(zclient):
    assert zclient.post("/api/finance/sales", json={"day": "2026-12-08", "mp": "avito", "sku": "A", "qty": 1, "price": 1}).status_code == 422
    assert zclient.post("/api/finance/sales", json={"day": "2026-12-08", "mp": "wb", "sku": "Z", "qty": 1, "price": 1}).status_code == 422
    assert zclient.post("/api/finance/sales", json={"day": "2026-12-08", "mp": "wb", "sku": "A", "qty": 0, "price": 1}).status_code == 422
    assert zclient.post("/api/finance/receipts", json={"day": "2026-12-08", "sku": "NEW", "qty": 1, "price": 1}).status_code == 422
    assert zclient.post("/api/finance/receipts", json={"day": "2026-12-08", "sku": "NEW", "name": "Новый", "qty": 1, "price": 1}).status_code == 201
    assert zclient.get("/api/finance/summary?from=2026-12-07&to=2026-12-01").status_code == 422


def test_oversell_shown_as_problem(zclient):
    zclient.post("/api/finance/sales", json={"day": "2026-12-09", "mp": "ozon", "sku": "A", "qty": 5, "price": 1500})
    s = zclient.get("/api/finance/summary").json()
    assert s["problems"] and "не хватило 4 шт" in s["problems"][0]
