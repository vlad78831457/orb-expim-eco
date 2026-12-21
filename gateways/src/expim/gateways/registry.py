"""Какие шлюзы включены: EXPIM_GATEWAYS=mock (по умолчанию, тестовые данные) | live (API площадок, ключи из окружения)."""
import os

from .mock import OzonMock, WbMock
from .ozon import OzonGateway
from .wb import WbGateway


def gateways(mode: str | None = None) -> dict:
    mode = mode or os.environ.get("EXPIM_GATEWAYS", "mock")
    if mode == "mock":
        return {"ozon": OzonGateway(OzonMock.load("ozon"), page_size=50), "wb": WbGateway(WbMock.load("wb"), limit=100)}
    if mode == "live":
        return {"ozon": OzonGateway.live(), "wb": WbGateway.live()}
    raise ValueError(f"EXPIM_GATEWAYS: mock или live, а не {mode!r}")
