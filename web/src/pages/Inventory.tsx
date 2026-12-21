// Страница модуля inventory: остатки по складам площадок, дни запаса, сколько докупить.
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmt, stockClass } from "../lib/format";
import type { Inventory as Data } from "../lib/types";

export function Inventory() {
  const [mp, setMp] = useState("");
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.inventory(mp || undefined).then(setData, (e) => setErr(String(e))); }, [mp]);
  return (
    <>
      <div className="bar">
        <label>Площадка <select value={mp} onChange={(e) => setMp(e.target.value)}>
          <option value="">все</option><option value="ozon">Ozon</option><option value="wb">WB</option></select></label>
      </div>
      {err && <p className="err">{err}</p>}
      {data && (
        <>
          <div className="tiles">
            {([["Остаток, шт", data.total.stock], ["По себестоимости", data.total.value], ["Кончается", data.total.running_out],
               ["Залежалось", data.total.overstock]] as const).map(([n, v]) => <div className="tile" key={n}>{n}<b>{fmt(v)}</b></div>)}
          </div>
          <table>
            <thead><tr><th>Артикул</th><th>Товар</th><th>Площадка</th><th>Остаток</th><th>Склады</th><th>Продаж в день</th>
              <th>Дней запаса</th><th>Докупить</th><th>Себест. остатка</th><th>Статус</th></tr></thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={r.sku + r.mp} className={stockClass(r.status)}>
                  <td>{r.sku}</td><td>{r.name}</td><td>{r.mp}</td><td>{fmt(r.stock)}</td>
                  <td>{Object.entries(r.by_warehouse).map(([w, q]) => `${w}: ${q}`).join(", ")}</td>
                  <td>{fmt(r.per_day)}</td><td>{fmt(r.days_left)}</td><td>{r.reorder_qty ? fmt(r.reorder_qty) : ""}</td>
                  <td>{fmt(r.stock_value)}</td><td>{r.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p><small>Остаток — последний снимок по каждому складу; скорость — продажи минус возвраты за 14 дней. Кончается — меньше 14 дней, залежался — больше 90 или без продаж; «докупить» — до 45 дней запаса.</small></p>
        </>
      )}
    </>
  );
}
