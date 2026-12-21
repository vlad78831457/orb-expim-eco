"""Адаптеры: выгрузка источника → факты единой модели. Новый источник — новый файл с функцией read(path)."""
from . import ozon, wb, purchases

REGISTRY = {"ozon": ozon.read, "wb": wb.read, "purchases": purchases.read}
