"""Wildberries API. Ключ: WB_TOKEN (категории «Статистика» и «Контент»).

Методы: content-api /content/v2/get/cards/list — карточки; statistics-api /api/v5/supplier/reportDetailByPeriod — отчёт
о реализации (листание по rrdid). Поля сверить с текущей документацией: WB переводит отчёт на новую версию
(docs/GATEWAYS.md). Меняется только этот файл.
"""
from datetime import date, datetime

from expim.core.contracts import Fact, Listing

from .base import HttpTransport, Pulled, Transport, need_env


class WbGateway:
    mp = "wb"

    def __init__(self, stats: Transport, content: Transport | None = None, limit: int = 100000):
        self.stats, self.content, self.limit = stats, content or stats, limit

    @classmethod
    def live(cls):
        (tok,) = need_env("WB_TOKEN")
        h = {"Authorization": tok}
        return cls(HttpTransport("https://statistics-api.wildberries.ru", h), HttpTransport("https://content-api.wildberries.ru", h))

    def listings(self) -> list[Listing]:
        out, cursor = [], {"limit": 100}
        while True:
            r = self.content.call("POST", "/content/v2/get/cards/list",
                                  body={"settings": {"cursor": cursor, "filter": {"withPhoto": -1}}})
            out += [Listing("wb", str(c["nmID"]), c["vendorCode"], c.get("title", ""),
                            tuple(b for s in c.get("sizes", []) for b in s.get("skus", []))) for c in r["cards"]]
            if r["cursor"]["total"] < cursor["limit"]:
                return out
            cursor = {"limit": 100, "updatedAt": r["cursor"]["updatedAt"], "nmID": r["cursor"]["nmID"]}

    def pull(self, day_from: date, day_to: date, listings: list[Listing]) -> Pulled:
        by_nm = {x.mp_id: x.article for x in listings if x.mp == "wb"}
        res, rrdid = Pulled(), 0
        while True:
            rows = self.stats.call("GET", "/api/v5/supplier/reportDetailByPeriod",
                                   params={"dateFrom": str(day_from), "dateTo": str(day_to), "limit": self.limit, "rrdid": rrdid})
            if not rows:
                return res
            for row in rows:
                self._row(row, by_nm, res)
            rrdid = rows[-1]["rrd_id"]

    @staticmethod
    def _row(row: dict, by_nm: dict, res: Pulled):
        op = row["supplier_oper_name"]
        day = datetime.strptime(row["sale_dt"][:10], "%Y-%m-%d").date()
        sku = by_nm.get(str(row["nm_id"])) or row.get("sa_name")
        if str(row["nm_id"]) not in by_nm:
            res.unknown_items.add(str(row["nm_id"]))
        src = f"wb:rrd:{row['rrd_id']}"
        if op in ("Продажа", "Возврат"):
            kind = "sale" if op == "Продажа" else "return"
            res.facts.append(Fact(day, kind, sku, row["quantity"], row["retail_amount"], "wb", src))
            fee = round(row["retail_amount"] - row["ppvz_for_pay"], 2)
            if kind == "sale" and fee > 0:  # вознаграждение WB = реализовано − к перечислению продавцу
                res.facts.append(Fact(day, "commission", sku, 0, fee, "wb", src + "#commission"))
        elif op == "Логистика":
            res.facts.append(Fact(day, "logistics", sku, 0, row["delivery_rub"], "wb", src))
        else:
            res.skip(op)

    def stocks(self, day: date, listings: list[Listing]) -> Pulled:
        """Остатки на складах WB — факты stock (снимок на день). statistics-api /api/v1/supplier/stocks."""
        by_nm = {x.mp_id: x.article for x in listings if x.mp == "wb"}
        res = Pulled()
        for r in self.stats.call("GET", "/api/v1/supplier/stocks", params={"dateFrom": "2019-06-20"}) or []:
            sku = by_nm.get(str(r["nmId"])) or r["supplierArticle"]
            res.facts.append(Fact(day, "stock", sku, r["quantity"], 0, "wb",
                                  f"wb:stock:{day}:{r['warehouseName']}:{r['nmId']}", r["warehouseName"]))
        return res
