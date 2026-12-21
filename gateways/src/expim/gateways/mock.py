"""Мок-серверы площадок: отвечают как API (пути, листание, фильтр дат) по тестовым данным gateways/fixtures/demo/*.json.
Шлюз не знает, что говорит с моком: проверяется тот же разбор и то же листание, что и в бою."""
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[3] / "fixtures" / "demo"


class MockServer:
    def __init__(self, data: dict):
        self.data, self.calls = data, []

    @classmethod
    def load(cls, mp: str, folder: Path = FIXTURES):
        return cls(json.loads((folder / f"{mp}.json").read_text(encoding="utf-8")))

    def call(self, method, path, *, params=None, body=None):
        self.calls.append(path)
        h = self.routes.get((method, path))
        if not h:
            raise LookupError(f"мок: нет метода {method} {path}")
        return h(self, params or {}, body or {})


class OzonMock(MockServer):
    def product_list(self, _, body):
        items = [{"product_id": p["product_id"], "offer_id": p["offer_id"]} for p in self.data["products"]]
        start = int(body.get("last_id") or 0)
        page = items[start:start + body["limit"]]
        return {"result": {"items": page, "total": len(items), "last_id": str(start + len(page)) if page else ""}}

    def product_info(self, _, body):
        ids = set(body["product_id"])
        return {"items": [p for p in self.data["products"] if p["product_id"] in ids]}

    def transactions(self, _, body):
        d = body["filter"]["date"]
        ops = [o for o in self.data["operations"] if d["from"][:10] <= o["operation_date"][:10] <= d["to"][:10]]
        n = body["page_size"]
        pages = max(1, -(-len(ops) // n))
        return {"result": {"operations": ops[(body["page"] - 1) * n: body["page"] * n], "page_count": pages, "row_count": len(ops)}}

    def stocks(self, _, body):
        rows = self.data.get("stocks", [])
        return {"result": {"rows": rows[body["offset"]: body["offset"] + body["limit"]]}}

    routes = {("POST", "/v3/product/list"): product_list, ("POST", "/v3/product/info/list"): product_info,
              ("POST", "/v2/analytics/stock_on_warehouses"): stocks,
              ("POST", "/v3/finance/transaction/list"): transactions}


class WbMock(MockServer):
    def cards(self, _, body):
        c = body["settings"]["cursor"]
        cards = sorted(self.data["cards"], key=lambda x: x["nmID"])
        after = [x for x in cards if "nmID" not in c or x["nmID"] > c["nmID"]][: c["limit"]]
        last = after[-1]["nmID"] if after else c.get("nmID", 0)
        return {"cards": after, "cursor": {"updatedAt": "2026-11-30T00:00:00Z", "nmID": last, "total": len(after)}}

    def report(self, params, _):
        rows = [r for r in self.data["report"] if params["dateFrom"] <= r["sale_dt"][:10] <= params["dateTo"]
                and r["rrd_id"] > int(params["rrdid"])]
        return rows[: int(params["limit"])]

    def stocks(self, _p, _b):
        return self.data.get("stocks", [])

    routes = {("POST", "/content/v2/get/cards/list"): cards, ("GET", "/api/v5/supplier/reportDetailByPeriod"): report,
              ("GET", "/api/v1/supplier/stocks"): stocks}
