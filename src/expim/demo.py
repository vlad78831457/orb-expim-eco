"""Демо-данные: детерминированно (seed), чтобы цифры на экране и в тестах совпадали. python -m expim.demo <папка>."""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ITEMS = [  # артикул, название, закупка ₽, цена ₽, логистика ₽/шт, комиссия Ozon, комиссия WB
    ("KET-01", "Чайник стеклянный 1,7 л", 780, 1990, 120, 0.15, 0.17),
    ("BOT-05", "Бутылка спортивная 0,7 л", 140, 590, 95, 0.18, 0.21),
    ("LMP-12", "Лампа настольная LED", 1150, 2490, 260, 0.16, 0.18),
    ("TOW-03", "Полотенце махровое 70×140", 310, 690, 85, 0.17, 0.20),
    ("MAT-20", "Коврик для йоги 6 мм", 520, 890, 310, 0.17, 0.22),  # убыточный: тяжёлая логистика
    ("CUP-07", "Кружка термо 350 мл", 260, 990, 70, 0.15, 0.19),
]


def build(out: Path, days: int = 28, start: date = date(2026, 11, 1)) -> None:
    rnd = random.Random(21)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "purchases.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Дата", "Артикул", "Количество", "Цена закупки"])
        for sku, _, cost, *_ in ITEMS:
            w.writerow([start.isoformat(), sku, 200, cost])
            w.writerow([(start + timedelta(days=14)).isoformat(), sku, 100, round(cost * 1.06)])
    with open(out / "ozon-2026-11.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Дата", "Артикул", "Наименование", "Тип операции", "Количество", "Сумма", "Комиссия", "Логистика"])
        for d in range(days):
            day = (start + timedelta(days=d)).strftime("%d.%m.%Y")
            for sku, name, _, price, log, com, _ in ITEMS:
                q = rnd.randint(0, 4)
                if q:
                    s = q * price
                    w.writerow([day, sku, name, "Продажа", q, s, round(s * com, 2), q * log])
                if rnd.random() < 0.05:
                    w.writerow([day, sku, name, "Возврат", 1, price, 0, log])
    with open(out / "wb-2026-11.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Дата продажи", "Артикул поставщика", "Предмет", "Обоснование для оплаты", "Кол-во",
                    "Вайлдберриз реализовал Товар (Пр)", "Вознаграждение Вайлдберриз (ВВ)", "Услуги по доставке товара покупателю"])
        for d in range(days):
            day = (start + timedelta(days=d)).isoformat()
            for sku, name, _, price, log, _, com in ITEMS:
                q = rnd.randint(0, 3)
                if q:
                    s = q * price * 0.95
                    w.writerow([day, sku, name, "Продажа", q, round(s, 2), round(s * com, 2), 0])
                    w.writerow([day, sku, name, "Логистика", 0, 0, 0, round(q * log * 1.1, 2)])
                if rnd.random() < 0.04:
                    w.writerow([day, sku, name, "Возврат", 1, round(price * 0.95, 2), 0, 0])


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "data/demo"))
