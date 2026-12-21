"""Транспорт: HTTP к площадке или мок. Ключи — только из окружения, в код и логи не попадают."""
import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol

from expim.core.contracts import Fact, Listing


class Transport(Protocol):
    def call(self, method: str, path: str, *, params: dict | None = None, body: dict | None = None): ...


class HttpTransport:
    def __init__(self, base_url: str, headers: dict[str, str], timeout: float = 60):
        self.base_url, self.headers, self.timeout = base_url.rstrip("/"), headers, timeout

    def call(self, method, path, *, params=None, body=None):
        url = self.base_url + path + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={**self.headers, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            raw = r.read()
        return json.loads(raw) if raw else None


def need_env(*names: str) -> list[str]:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise RuntimeError(f"live-шлюз: нет переменных окружения {missing} (ключ вводит владелец)")
    return [os.environ[n] for n in names]


@dataclass
class Pulled:
    """Результат загрузки с площадки: факты + что не разобрано (не теряем молча, а показываем)."""
    facts: list[Fact] = field(default_factory=list)
    unknown_ops: dict[str, int] = field(default_factory=dict)
    unknown_items: set[str] = field(default_factory=set)

    def skip(self, op: str):
        self.unknown_ops[op] = self.unknown_ops.get(op, 0) + 1


class Gateway(Protocol):
    mp: str

    def listings(self) -> list[Listing]: ...
    def pull(self, day_from, day_to, listings: list[Listing]) -> Pulled: ...
