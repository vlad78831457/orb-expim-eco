"""Скриншоты для демонстрации: проходит по вкладкам, сохраняет PNG.
Запуск — в контейнере Playwright рядом со стеком: make screens (см. Makefile).
SET=zadanie — данные задания (первый запуск по умолчанию), только просмотр: данные стенда не меняются.
SET=demo — ноябрьский мок (EXPIM_DATASET=demo): цепочка процессов, заводит товар и связывает карточку."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://web"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/out")
SET = sys.argv[3] if len(sys.argv) > 3 else "zadanie"
OUT.mkdir(parents=True, exist_ok=True)


def shot(page, name, full=True):
    page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("✓", name)


def tab(page, text):
    page.get_by_role("button", name=text, exact=True).click()


def zadanie(page):
    page.goto(URL)
    page.get_by_text("Заработали (прибыль)").wait_for()
    shot(page, "10-svodka")
    page.locator("tr.click", has_text="Товар А").filter(has_text="ozon").first.click()
    page.get_by_text("Из чего сложилось").wait_for()
    page.locator("#detail").scroll_into_view_if_needed()
    page.wait_for_timeout(800)
    page.locator("#detail").screenshot(path=str(OUT / "11-detalizaciya.png"))
    print("✓ 11-detalizaciya")
    dates = page.locator("input[type=date]")
    dates.nth(0).fill("2026-12-06")
    dates.nth(1).fill("2026-12-07")
    page.wait_for_timeout(800)
    page.evaluate("window.scrollTo(0, 0)")
    shot(page, "12-period", full=False)
    tab(page, "Операции")
    page.get_by_text("Поступления (3)").wait_for()
    shot(page, "13-operacii")


def demo(page):
    page.goto(URL)
    tab(page, "Эффективность")
    page.get_by_text("MAT-20").first.wait_for()
    shot(page, "01-effektivnost")
    page.locator("tr", has_text="MAT-20").first.click()
    page.get_by_text("источник:").wait_for()
    shot(page, "02-pochemu-tak")
    tab(page, "Склад")
    page.get_by_text("кончается").first.wait_for()
    shot(page, "03-sklad")
    tab(page, "Задачи")
    page.get_by_text("аналитик").first.wait_for()
    shot(page, "04-zadachi-signaly")
    page.get_by_placeholder("артикул").fill("TREE-01")
    page.get_by_placeholder("название").fill("Ёлка 150 см")
    page.get_by_role("button", name="завести").click()
    page.get_by_text("Новый товар Ёлка").wait_for()
    shot(page, "05-novyy-tovar")
    page.once("dialog", lambda d: d.accept("200 шт к праздникам"))
    page.locator(".task", has_text="Новый товар Ёлка").get_by_role("button", name="докупить").click()
    page.get_by_text("Докупить Ёлка").first.wait_for()
    shot(page, "06-analitik-zakupshchiku")
    tab(page, "Каталог")
    page.get_by_text("связать с LMP-12").wait_for()
    shot(page, "07-katalog")
    page.get_by_role("button", name="связать с LMP-12").click()
    page.wait_for_timeout(500)
    tab(page, "Эффективность")
    page.get_by_text("MAT-20").first.wait_for()
    shot(page, "08-effektivnost-posle-svyazi")
    tab(page, "Модули")
    page.get_by_text("Задачи и процессы").wait_for()
    shot(page, "09-moduli")


with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900}, locale="ru-RU")
    {"zadanie": zadanie, "demo": demo}[SET](page)
    b.close()
