"""Ozon Seller API (api-seller.ozon.ru). Ключи: OZON_CLIENT_ID, OZON_API_KEY.

Методы: /v3/product/list + /v3/product/info/list — карточки; /v3/finance/transaction/list — операции.
Поля разбора сверить с текущей документацией перед боевым включением: Ozon переводит финансы на /v1/finance/accrual/*
(docs/GATEWAYS.md). Меняется только этот файл — модель фактов и модули остаются.
"""
from datetime import date, datetime

from expim.core.contracts import Fact, Listing

from .base import HttpTransport, Pulled, Transport, need_env

SALE, RETURN = "OperationAgentDeliveredToCustomer", "ClientReturnAgentOperation"


class OzonGateway:
    mp = "ozon"

    def __init__(self, t: Transport, page_size: int = 1000):
        self.t, self.page_size = t, page_size

    @classmethod
    def live(cls):
        cid, key = need_env("OZON_CLIENT_ID", "OZON_API_KEY")
        return cls(HttpTransport("https://api-seller.ozon.ru", {"Client-Id": cid, "Api-Key": key}))

    def listings(self) -> list[Listing]:
        ids, last = [], ""
        while True:
            r = self.t.call("POST", "/v3/product/list", body={"filter": {"visibility": "ALL"}, "last_id": last, "limit": self.page_size})["result"]
            ids += [x["product_id"] for x in r["items"]]
            last = r.get("last_id", "")
            if not r["items"] or not last or len(ids) >= r.get("total", 0):
                break
        out = []
        for i in range(0, len(ids), self.page_size):
            r = self.t.call("POST", "/v3/product/info/list", body={"product_id": ids[i:i + self.page_size]})
            out += [Listing("ozon", str(x["sku"]), x["offer_id"], x["name"], tuple(x.get("barcodes") or ())) for x in r["items"]]
        return out

    def pull(self, day_from: date, day_to: date, listings: list[Listing]) -> Pulled:
        by_id = {x.mp_id: x.article for x in listings if x.mp == "ozon"}
        res, page = Pulled(), 1
        while True:
            r = self.t.call("POST", "/v3/finance/transaction/list", body={
                "filter": {"date": {"from": f"{day_from}T00:00:00.000Z", "to": f"{day_to}T23:59:59.999Z"},
                           "operation_type": [], "posting_number": "", "transaction_type": "all"},
                "page": page, "page_size": self.page_size})["result"]
            for op in r["operations"]:
                self._op(op, by_id, res)
            if page >= r.get("page_count", 1):
                return res
            page += 1

    @staticmethod
    def _op(op: dict, by_id: dict, res: Pulled):
        kind = {SALE: "sale", RETURN: "return"}.get(op["operation_type"])
        if not kind or not op.get("items"):
            res.skip(op["operation_type"])
            return
        day = datetime.strptime(op["operation_date"][:10], "%Y-%m-%d").date()
        ozon_sku = str(op["items"][0]["sku"])
        sku = by_id.get(ozon_sku)
        if not sku:
            res.unknown_items.add(ozon_sku)
            sku = f"ozon:{ozon_sku}"
        src = f"ozon:op:{op['operation_id']}"
        res.facts.append(Fact(day, kind, sku, len(op["items"]), abs(op["accruals_for_sale"]), "ozon", src))
        if kind == "sale" and op.get("sale_commission"):
            res.facts.append(Fact(day, "commission", sku, 0, abs(op["sale_commission"]), "ozon", src + "#commission"))
        logistics = abs(sum(s["price"] for s in op.get("services", [])))
        if logistics:
            res.facts.append(Fact(day, "logistics", sku, 0, round(logistics, 2), "ozon", src + "#logistics"))

    def stocks(self, day: date, listings: list[Listing]) -> Pulled:
        """Остатки FBO по складам Ozon на день — факты stock (снимок). /v2/analytics/stock_on_warehouses."""
        by_id = {x.mp_id: x.article for x in listings if x.mp == "ozon"}
        res, offset = Pulled(), 0
        while True:
            rows = self.t.call("POST", "/v2/analytics/stock_on_warehouses",
                               body={"limit": self.page_size, "offset": offset, "warehouse_type": "ALL"})["result"]["rows"]
            for r in rows:
                sku = by_id.get(str(r["sku"])) or r.get("item_code") or f"ozon:{r['sku']}"
                res.facts.append(Fact(day, "stock", sku, r["free_to_sell_amount"], 0, "ozon",
                                      f"ozon:stock:{day}:{r['warehouse_name']}:{r['sku']}", r["warehouse_name"]))
            if len(rows) < self.page_size:
                return res
            offset += len(rows)
