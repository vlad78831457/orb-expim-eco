"""Скриншоты для демонстрации: проходит по вкладкам и по цепочке процессов, сохраняет PNG.
Запуск — в контейнере Playwright рядом со стеком: make screens URL=http://web (см. Makefile)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://web"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/out")
OUT.mkdir(parents=True, exist_ok=True)


def shot(page, name):
    page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
    print("✓", name)


def tab(page, text):
    page.get_by_role("button", name=text, exact=True).click()


with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900}, locale="ru-RU")
    page.goto(URL)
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
    b.close()
