"""Движок: событие → задачи по правилам. Правила — данные (rules.json): on — вид события, when — условие на поля,
role — кому, title — шаблон по полям события, results — варианты закрытия. Закрытие задачи — событие task.done."""
import json
from importlib import resources
from string import Formatter

from expim.core.contracts import ROLES, Event, Task
from expim.core.events import EventBus
from expim.core.storage import WorkStore


def load_rules() -> list[dict]:
    return json.loads(resources.files(__package__).joinpath("rules.json").read_text(encoding="utf-8"))


def check_rules(rules: list[dict]) -> list[str]:
    """Ошибки в правилах: неизвестная роль, поле шаблона не из известных, дубли id."""
    known = {"sku", "name", "mp", "stock", "days_left", "days_text", "reorder_qty", "margin", "missing", "missing_on",
             "qty_text", "mp_text", "note_text", "note", "result", "role", "task_id"}
    errs, ids = [], set()
    for r in rules:
        if r["id"] in ids:
            errs.append(f"{r['id']}: повтор id")
        ids.add(r["id"])
        if r["role"] not in ROLES:
            errs.append(f"{r['id']}: роль {r['role']} не из {sorted(ROLES)}")
        errs += [f"{r['id']}: поле {{{f}}} неизвестно" for _, f, _, _ in Formatter().parse(r["title"]) if f and f not in known]
    return errs


class _Blank(dict):
    def __missing__(self, k):
        return ""


def fields(p: dict) -> dict:
    """Поля для шаблонов: данные события + готовые кусочки текста."""
    return _Blank({**p, "qty_text": f": {p['reorder_qty']} шт" if p.get("reorder_qty") else "",
                   "mp_text": f" на {p['mp']}" if p.get("mp") else "", "note_text": f" — {p['note']}" if p.get("note") else ""})


class Engine:
    def __init__(self, store: WorkStore, bus: EventBus, rules: list[dict] | None = None):
        self.store, self.bus, self.rules = store, bus, rules if rules is not None else load_rules()
        bad = check_rules(self.rules)
        if bad:
            raise ValueError("правила автоматизации: " + "; ".join(bad))
        bus.subscribe(self.on_event)

    def on_event(self, event_id: int, e: Event) -> None:
        for r in self.rules:
            if r["on"] != e.kind or any(e.payload.get(k) != v for k, v in r.get("when", {}).items()):
                continue
            topic = f"{r['id']}:{e.payload.get('sku')}:{e.payload.get('mp')}"
            if self.store.open_topic(topic):  # по этой теме уже есть открытая задача — не плодим
                continue
            payload = {k: v for k, v in e.payload.items() if k not in ("role", "result", "task_id")}
            self.store.add_task(Task(0, r["role"], r["title"].format_map(fields(e.payload)), e.payload.get("sku"), r["id"], topic,
                                     payload, r.get("results", []), parent_id=e.payload.get("task_id"), event_id=event_id))

    def done(self, task_id: int, result: str | None = None, note: str | None = None) -> Task:
        t = self.store.task(task_id)
        if t is None:
            raise LookupError(f"нет задачи {task_id}")
        if t.status == "done":
            raise PermissionError(f"задача {task_id} уже закрыта")
        if t.results and result not in t.results:
            raise ValueError(f"итог — одно из {t.results}")
        if not t.results and result is not None:
            raise ValueError("у этой задачи нет вариантов итога — просто «готово»")
        self.store.close_task(task_id, result, note)
        self.bus.emit("task.done", f"task.done:{task_id}", {**t.payload, "role": t.role, "result": result, "note": note, "task_id": task_id})
        return self.store.task(task_id)
