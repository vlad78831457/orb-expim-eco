-- События (outbox) и задачи — общие данные для автоматизации процессов.
-- Событие пишется один раз по ключу (повтор сигнала — не новое событие). Задача меняет статус — это не журнал фактов.
CREATE TABLE events (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, key TEXT NOT NULL UNIQUE, payload TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE tasks (
  id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES events(id), parent_id INTEGER REFERENCES tasks(id),
  rule TEXT NOT NULL, topic TEXT NOT NULL, role TEXT NOT NULL, title TEXT NOT NULL, sku TEXT,
  payload TEXT NOT NULL, results TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')), result TEXT, note TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, done_at TEXT
);
CREATE INDEX tasks_role_status ON tasks(role, status);
CREATE INDEX tasks_topic ON tasks(topic, status);
