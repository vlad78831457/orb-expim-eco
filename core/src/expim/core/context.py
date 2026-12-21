"""Что ядро даёт модулю: хранилище (за интерфейсом), шлюзы и шину событий. Модуль не создаёт их сам."""
from dataclasses import dataclass, field

from .events import EventBus
from .storage import Storage


@dataclass
class Ctx:
    store: Storage
    gateways: dict = field(default_factory=dict)
    events: EventBus | None = None

    def __post_init__(self):
        if self.events is None:
            self.events = EventBus(self.store)
