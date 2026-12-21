// Страница модуля catalog: товары и карточки площадок, расхождения, связь по штрихкоду.
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { CatalogRow, Issue } from "../lib/types";

export function Catalog() {
  const [rows, setRows] = useState<CatalogRow[]>([]);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [err, setErr] = useState("");
  const load = () => Promise.all([api.catalog(), api.issues()]).then(([c, i]) => { setRows(c); setIssues(i); }, (e) => setErr(String(e)));
  useEffect(() => { load(); }, []);

  const link = (i: Issue) => i.mp && i.mp_id && i.suggest && api.link(i.mp, i.mp_id, i.suggest).then(load, (e) => setErr(String(e)));

  return (
    <>
      {err && <p className="err">{err}</p>}
      <h3>Расхождения ({issues.length})</h3>
      <ul className="issues">
        {issues.map((i) => (
          <li key={i.text}>
            {i.text}
            {i.suggest && <> — <button onClick={() => link(i)}>связать с {i.suggest}</button> <small>{i.why}</small></>}
          </li>
        ))}
      </ul>
      <h3>Товары</h3>
      <table>
        <thead><tr><th>Наш артикул</th><th>Товар</th><th>Ozon</th><th>WB</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.sku}>
              <td>{r.sku}</td><td>{r.name}</td>
              {(["ozon", "wb"] as const).map((mp) => (
                <td key={mp}>{r.listings[mp].length ? r.listings[mp].map((l) => `${l.mp_id} (${l.article})`).join(", ") : <span className="miss">нет</span>}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
