"""Шина событий: модуль сообщает, что случилось; подписчики (автоматизация) реагируют сразу, в том же процессе.
Событие сохраняется (outbox) один раз по ключу — повтор сигнала не будит подписчиков второй раз.
Модули не зовут друг друга напрямую: каталог не знает про задачи, автоматизация — про каталог."""
from collections.abc import Callable

from .contracts import Event
from .storage import WorkStore


class EventBus:
    def __init__(self, store: WorkStore):
        self.store, self.handlers = store, []

    def subscribe(self, handler: Callable[[int, Event], None]) -> None:
        self.handlers.append(handler)

    def emit(self, kind: str, key: str, payload: dict) -> int | None:
        e = Event(kind, key, payload)
        event_id = self.store.add_event(e)
        if event_id is not None:
            for h in self.handlers:
                h(event_id, e)
        return event_id
