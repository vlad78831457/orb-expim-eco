"""Что ядро даёт модулю: хранилище (за интерфейсом) и шлюзы. Модуль не создаёт их сам."""
from dataclasses import dataclass, field

from .storage import Storage


@dataclass
class Ctx:
    store: Storage
    gateways: dict = field(default_factory=dict)
