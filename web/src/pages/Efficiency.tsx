// Страница модуля product_efficiency.
import { useEffect, useState } from "react";
import { api, type Filter } from "../lib/api";
import { fmt, nextSort, rowClass, sortRows, type Sort } from "../lib/format";
import type { Efficiency as Data, EfficiencyRow, Explain } from "../lib/types";

const COLS: [keyof EfficiencyRow, string][] = [
  ["sku", "Артикул"], ["name", "Товар"], ["mp", "Площадка"], ["net_qty", "Шт"], ["revenue", "Выручка"],
  ["commission", "Комиссия"], ["logistics", "Логистика"], ["cogs", "Себест."], ["margin", "Маржа"],
  ["margin_pct", "Маржа %"], ["roi_pct", "ROI %"], ["status", "Статус"],
];

export function Efficiency() {
  const [f, setF] = useState<Filter>({ byMp: true });
  const [data, setData] = useState<Data | null>(null);
  const [sort, setSort] = useState<Sort<keyof EfficiencyRow & string>>({ key: "margin", dir: 1 });
  const [why, setWhy] = useState<Explain | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => { api.efficiency(f).then(setData, (e) => setErr(String(e))); }, [f]);

  const open = (r: EfficiencyRow) =>
    api.explain(r.sku, r.mp === "all" ? undefined : r.mp).then(setWhy, (e) => setErr(String(e)));

  return (
    <>
      <div className="bar">
        <label>Площадка{" "}
          <select value={f.mp ?? ""} onChange={(e) => setF({ ...f, mp: e.target.value || undefined })}>
            <option value="">все</option><option value="ozon">Ozon</option><option value="wb">WB</option>
          </select>
        </label>
        <label>с <input type="date" value={f.from ?? ""} onChange={(e) => setF({ ...f, from: e.target.value || undefined })} /></label>
        <label>по <input type="date" value={f.to ?? ""} onChange={(e) => setF({ ...f, to: e.target.value || undefined })} /></label>
        <label><input type="checkbox" checked={f.byMp} onChange={(e) => setF({ ...f, byMp: e.target.checked })} /> по площадкам</label>
        <a href={api.csvUrl(f)}>CSV для Google Таблиц</a>
      </div>
      {err && <p className="err">{err}</p>}
      {data && (
        <>
          <div className="tiles">
            {([["Выручка", data.total.revenue], ["Маржа", data.total.margin], ["Маржа %", data.total.margin_pct],
               ["Убыточных", data.total.unprofitable]] as const).map(([n, v]) => <div className="tile" key={n}>{n}<b>{fmt(v)}</b></div>)}
          </div>
          <table>
            <thead><tr>{COLS.map(([k, t]) => <th key={k} onClick={() => setSort(nextSort(sort, k))}>{t}{sort.key === k ? (sort.dir > 0 ? " ▲" : " ▼") : ""}</th>)}</tr></thead>
            <tbody>
              {sortRows(data.rows as unknown as Record<string, unknown>[], sort).map((x) => {
                const r = x as unknown as EfficiencyRow;
                return <tr key={r.sku + r.mp} className={rowClass(r)} onClick={() => open(r)}>{COLS.map(([k]) => <td key={k}>{fmt(r[k])}</td>)}</tr>;
              })}
            </tbody>
          </table>
        </>
      )}
      {why && (
        <div className="card">
          <b>{why.sku} · {why.mp ?? "все площадки"}</b>
          {why.text && <p>{why.text}</p>}
          <ul>{why.rules.map((x) => <li key={x}>{x}</li>)}</ul>
          <small>источник: {why.source === "claude" ? "Claude по цифрам расчёта" : "правила (без ключа модели)"}</small>
        </div>
      )}
      <p><small>Строка — товар на площадке. Красным — убыток, жёлтым — маржа ниже 10 %, серым — нет себестоимости (см. «Каталог»). Клик — «почему так».</small></p>
    </>
  );
}
