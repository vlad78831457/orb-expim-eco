"""Тестовые данные (детерминированно, seed 21): ответы API Ozon и WB для мок-серверов, закупки, CSV-выгрузки.
python -m expim.gateways.demo [gateways/fixtures]  →  demo/ozon.json, demo/wb.json, demo/purchases.csv, ozon-2026-11.csv, wb-2026-11.csv
Нарочно в данных: коврик убыточен (тяжёлая логистика); лампа на WB заведена с артикулом LMP12 (связать по штрихкоду);
кружка только на Ozon; среди операций есть хранение — шлюз показывает его как неразобранное, а не теряет молча."""
import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ITEMS = [  # наш артикул, название, закупка, цена, логистика/шт, комиссия Ozon, комиссия WB, Ozon sku, WB nmID, штрихкод, артикул на WB
    ("KET-01", "Чайник стеклянный 1,7 л", 780, 1990, 120, 0.15, 0.17, 1500011, 210001, "4600000000011", "KET-01"),
    ("BOT-05", "Бутылка спортивная 0,7 л", 140, 590, 95, 0.18, 0.21, 1500055, 210005, "4600000000055", "BOT-05"),
    ("LMP-12", "Лампа настольная LED", 1150, 2490, 260, 0.16, 0.18, 1500122, 210012, "4600000000122", "LMP12"),
    ("TOW-03", "Полотенце махровое 70×140", 310, 690, 85, 0.17, 0.20, 1500033, 210003, "4600000000033", "TOW-03"),
    ("MAT-20", "Коврик для йоги 6 мм", 520, 890, 310, 0.17, 0.22, 1500200, 210020, "4600000000200", "MAT-20"),
    ("CUP-07", "Кружка термо 350 мл", 260, 990, 70, 0.15, 0.19, 1500077, None, "4600000000077", None),
]
START, DAYS = date(2026, 11, 1), 28
# Остатки на конец периода (по складам), без случайности: чайник и кружка на Ozon кончаются, коврик залежался.
STOCKS = {  # наш артикул: (Ozon: Хоругвино, Казань), (WB: Коледино, Электросталь)
    "KET-01": ((8, 4), (35, 25)), "BOT-05": ((40, 30), (30, 20)), "LMP-12": ((25, 20), (5, 3)),
    "TOW-03": ((35, 25), (25, 15)), "MAT-20": ((180, 120), (150, 100)), "CUP-07": ((3, 2), None),
}
OZON_WH, WB_WH = ("Хоругвино", "Казань"), ("Коледино", "Электросталь")


def build(out: Path) -> None:
    rnd = random.Random(21)
    demo = out / "demo"
    demo.mkdir(parents=True, exist_ok=True)
    ozon = {"products": [{"product_id": 900 + i, "offer_id": it[0], "name": it[1], "sku": it[7], "barcodes": [it[9]]}
                         for i, it in enumerate(ITEMS)], "operations": []}
    wb = {"cards": [{"nmID": it[8], "vendorCode": it[10], "title": it[1], "sizes": [{"skus": [it[9]]}]}
                    for it in ITEMS if it[8]], "report": []}
    ozon_csv, wb_csv = [], []
    op_id, rrd = 70000000, 500000000
    for d in range(DAYS):
        day = START + timedelta(days=d)
        for sku, name, _, price, log, com_o, com_w, o_sku, nm, _, wb_art in ITEMS:
            q = rnd.randint(0, 4)
            if q:
                op_id += 1
                s = q * price
                ozon["operations"].append({
                    "operation_id": op_id, "operation_type": "OperationAgentDeliveredToCustomer", "operation_date": f"{day} 00:00:00",
                    "accruals_for_sale": s, "sale_commission": -round(s * com_o, 2), "amount": round(s * (1 - com_o) - q * log, 2),
                    "type": "orders", "posting": {"posting_number": f"0{op_id}-0001-1"},
                    "items": [{"name": name, "sku": o_sku}] * q,
                    "services": [{"name": "MarketplaceServiceItemDirectFlowLogistic", "price": -q * log}]})
                ozon_csv.append([day.strftime("%d.%m.%Y"), sku, name, "Продажа", q, s, round(s * com_o, 2), q * log])
            if rnd.random() < 0.05:
                op_id += 1
                ozon["operations"].append({
                    "operation_id": op_id, "operation_type": "ClientReturnAgentOperation", "operation_date": f"{day} 00:00:00",
                    "accruals_for_sale": -price, "sale_commission": 0, "amount": -price - log, "type": "returns",
                    "posting": {"posting_number": f"0{op_id}-0001-1"}, "items": [{"name": name, "sku": o_sku}],
                    "services": [{"name": "MarketplaceServiceItemReturnFlowLogistic", "price": -log}]})
                ozon_csv.append([day.strftime("%d.%m.%Y"), sku, name, "Возврат", 1, price, 0, log])
            if not nm:
                continue
            q = rnd.randint(0, 3)
            if q:
                s = round(q * price * 0.95, 2)
                fee = round(s * com_w, 2)
                for oper, qty, retail, pay, deliv in (("Продажа", q, s, round(s - fee, 2), 0), ("Логистика", 0, 0, 0, round(q * log * 1.1, 2))):
                    rrd += 1
                    wb["report"].append({"rrd_id": rrd, "sale_dt": f"{day}T00:00:00", "nm_id": nm, "sa_name": wb_art,
                                         "subject_name": name, "supplier_oper_name": oper, "doc_type_name": oper, "quantity": qty,
                                         "retail_amount": retail, "ppvz_for_pay": pay, "delivery_rub": deliv})
                wb_csv += [[str(day), wb_art, name, "Продажа", q, s, fee, 0], [str(day), wb_art, name, "Логистика", 0, 0, 0, round(q * log * 1.1, 2)]]
            if rnd.random() < 0.04:
                rrd += 1
                r = round(price * 0.95, 2)
                wb["report"].append({"rrd_id": rrd, "sale_dt": f"{day}T00:00:00", "nm_id": nm, "sa_name": wb_art, "subject_name": name,
                                     "supplier_oper_name": "Возврат", "doc_type_name": "Возврат", "quantity": 1,
                                     "retail_amount": r, "ppvz_for_pay": r, "delivery_rub": 0})
                wb_csv.append([str(day), wb_art, name, "Возврат", 1, r, 0, 0])
        if day.weekday() == 6:  # хранение раз в неделю — операция, которую модуль пока не разбирает
            op_id += 1
            ozon["operations"].append({"operation_id": op_id, "operation_type": "OperationMarketplaceServiceStorage",
                                       "operation_date": f"{day} 00:00:00", "accruals_for_sale": 0, "sale_commission": 0,
                                       "amount": -350, "type": "services", "items": [], "services": []})
    for sku, name, *_rest in ITEMS:
        o_sku, nm, barcode, wb_art = _rest[5], _rest[6], _rest[7], _rest[8]
        oz, wbs = STOCKS[sku]
        ozon.setdefault("stocks", []).extend(
            {"sku": o_sku, "item_code": sku, "item_name": name, "free_to_sell_amount": q, "promised_amount": 0,
             "reserved_amount": 0, "warehouse_name": w} for w, q in zip(OZON_WH, oz))
        if nm and wbs:
            wb.setdefault("stocks", []).extend(
                {"lastChangeDate": f"{START + timedelta(days=DAYS - 1)}T00:00:00", "warehouseName": w, "supplierArticle": wb_art,
                 "nmId": nm, "barcode": barcode, "quantity": q, "quantityFull": q} for w, q in zip(WB_WH, wbs))
    (demo / "ozon.json").write_text(json.dumps(ozon, ensure_ascii=False, indent=1), encoding="utf-8")
    (demo / "wb.json").write_text(json.dumps(wb, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(demo / "purchases.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Дата", "Артикул", "Количество", "Цена закупки"])
        for sku, _, cost, *_ in ITEMS:
            w.writerow([START.isoformat(), sku, 200, cost])
            w.writerow([(START + timedelta(days=14)).isoformat(), sku, 100, round(cost * 1.06)])
    with open(out / "ozon-2026-11.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Дата", "Артикул", "Наименование", "Тип операции", "Количество", "Сумма", "Комиссия", "Логистика"])
        w.writerows(ozon_csv)
    with open(out / "wb-2026-11.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Дата продажи", "Артикул поставщика", "Предмет", "Обоснование для оплаты", "Кол-во",
                    "Вайлдберриз реализовал Товар (Пр)", "Вознаграждение Вайлдберриз (ВВ)", "Услуги по доставке товара покупателю"])
        w.writerows(wb_csv)


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "gateways/fixtures"))
