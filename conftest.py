"""pytest: пути частей (ядро, шлюзы, модули, api) и общая фикстура — приложение на демо-данных с мок-шлюзами."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))  # from conftest import FIXTURES
for p in sorted([*ROOT.glob("*/src"), *ROOT.glob("modules/*/src")]):
    sys.path.insert(0, str(p))

FIXTURES = ROOT / "gateways" / "fixtures"


@pytest.fixture
def store():
    from expim.core.sqlite import SqliteStorage
    return SqliteStorage(":memory:")


@pytest.fixture
def client(store):
    from fastapi.testclient import TestClient

    from expim.api.app import create_app
    from expim.gateways.registry import gateways
    return TestClient(create_app(store, gateways("mock"), first_run_seed=True))


@pytest.fixture
def zclient(store):
    """Приложение на данных тестового задания (Товар А и Б, декабрь)."""
    from fastapi.testclient import TestClient

    from expim.api.app import create_app
    from expim.gateways.registry import gateways
    return TestClient(create_app(store, gateways("mock"), first_run_seed=True, dataset="zadanie"))
