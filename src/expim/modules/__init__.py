"""Модули системы. Каждый — папка с manifest.json (что читает, что отдаёт) и чистым расчётом.

Реестр собирается из манифестов: новый модуль — новая папка, ядро не меняется.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent


def manifests() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob("*/manifest.json"))]
