"""Реестр модулей: каждый пакет expim.modules.<id> с manifest.json и api.router(). Новый модуль — новая папка modules/<id>."""
import importlib
import json
import pkgutil
from importlib import resources

import expim.modules


def modules() -> list[dict]:
    out = []
    for m in sorted(pkgutil.iter_modules(expim.modules.__path__), key=lambda m: m.name):
        man = json.loads(resources.files(f"expim.modules.{m.name}").joinpath("manifest.json").read_text(encoding="utf-8"))
        out.append({**man, "package": f"expim.modules.{m.name}"})
    return out


def routers(ctx) -> list:
    return [importlib.import_module(f"{m['package']}.api").router(ctx) for m in modules()]
