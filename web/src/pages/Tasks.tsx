// Страница модуля automation: задачи по ролям; итог задачи аналитика раздаёт следующие задачи по правилам.
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { byRole } from "../lib/format";
import type { Role, Task, Tasks as Data } from "../lib/types";

export function Tasks() {
  const [data, setData] = useState<Data | null>(null);
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [msg, setMsg] = useState("");
  const load = () => api.tasks().then(setData, (e) => setMsg(String(e)));
  useEffect(() => { load(); }, []);

  const close = (t: Task, result?: string) => {
    const note = result === "докупить" ? prompt("Сколько и зачем (необязательно)") ?? undefined : undefined;
    api.done(t.id, result, note).then((r) => { setMsg(r.next.length ? `Новые задачи: ${r.next.map((x) => x.title).join("; ")}` : "Готово"); load(); },
      (e) => setMsg(String(e)));
  };
  const create = () => api.newProduct(sku, name).then(() => { setMsg(`Заведён ${sku}: задачи аналитику и продажнику`); setSku(""); setName(""); load(); },
    (e) => setMsg(String(e)));
  const signals = () => api.signals().then((r) => { setMsg(`Новых событий: ${Object.values(r).reduce((a, b) => a + b, 0)}`); load(); });

  if (!data) return <p>{msg}</p>;
  const roles = Object.keys(data.roles) as Role[];
  const groups = byRole(data.tasks, roles);
  return (
    <>
      <div className="bar">
        <b>Новый товар</b>
        <input placeholder="артикул" value={sku} onChange={(e) => setSku(e.target.value)} />
        <input placeholder="название" value={name} onChange={(e) => setName(e.target.value)} />
        <button disabled={!sku || !name} onClick={create}>завести</button>
        <button onClick={signals}>проверить сигналы (склад, убытки)</button>
      </div>
      {msg && <p className="msg">{msg}</p>}
      <div className="board">
        {roles.map((role) => (
          <div className="col" key={role}>
            <h3>{data.roles[role]} ({groups[role].filter((t) => t.status === "open").length})</h3>
            {groups[role].map((t) => (
              <div className={`card task ${t.status}`} key={t.id}>
                <div>{t.title}</div>
                {t.status === "open" ? (
                  <div className="acts">{t.results.length ? t.results.map((r) => <button key={r} onClick={() => close(t, r)}>{r}</button>)
                    : <button onClick={() => close(t)}>готово</button>}</div>
                ) : <small>✓ {t.result ?? "готово"}{t.note ? ` — ${t.note}` : ""}</small>}
                {t.parent_id && <small> · из задачи #{t.parent_id}</small>}
              </div>
            ))}
          </div>
        ))}
      </div>
      <p><small>Правила — modules/automation/…/rules.json: событие → задача роли; итог аналитика «докупить» → закупщику, «поменять SEO» → продажнику.</small></p>
    </>
  );
}
