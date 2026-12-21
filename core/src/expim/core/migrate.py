"""Служба db: применить миграции к базе и выйти. python -m expim.core.migrate /db/expim.db"""
import sqlite3
import sys
from pathlib import Path

from .sqlite import migrate

if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "/db/expim.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    applied = migrate(sqlite3.connect(str(path)))
    print(f"db: {path} — применено миграций: {len(applied)} {applied}")
