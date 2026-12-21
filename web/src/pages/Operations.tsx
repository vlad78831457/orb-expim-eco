// Поступления, продажи и расходы — как записаны в журнале (текущие версии).
import { useEffect, useState } from "react";
import { api, type Filter } from "../lib/api";
import { fmt } from "../lib/format";
import type { Op, Operations as Data } from "../lib/types";

const KIND: Record<string, string> = { purchase: "поступление", sale: "продажа", return: "возврат", commission: "комиссия", logistics: "логистика", ads: "реклама" };

function Table({ title, ops, price }: { title: string; ops: Op[]; price?: boolean }) {
  return (
    <div className="card"><h3>{title} ({ops.length})</h3>
      <table className="fin small"><thead><tr><th>Дата</th><th>Вид</th><th>Товар</th><th>Площадка</th><th>Шт</th>{price && <th>Цена</th>}<th>Сумма</th><th>Источник</th></tr></thead>
        <tbody>{ops.map((o) => <tr key={o.source}><td>{o.day}</td><td>{KIND[o.kind] ?? o.kind}</td><td>{o.name ?? o.sku}</td><td>{o.mp ?? "—"}</td>
          <td>{o.qty || ""}</td>{price && <td>{fmt(o.price)}</td>}<td>{fmt(o.amount)}</td><td><small>{o.source}</small></td></tr>)}</tbody></table></div>
  );
}

export function Operations() {
  const [f, setF] = useState<Filter>({ byMp: true });
  const [data, setData] = useState<Data | null>(null);
  useEffect(() => { api.operations(f).then(setData); }, [f]);
  return (
    <>
      <div className="bar">
        <label>с <input type="date" value={f.from ?? ""} onChange={(e) => setF({ ...f, from: e.target.value || undefined })} /></label>
        <label>по <input type="date" value={f.to ?? ""} onChange={(e) => setF({ ...f, to: e.target.value || undefined })} /></label>
      </div>
      {data && <><Table title="Поступления" ops={data.receipts} price /><Table title="Продажи" ops={data.sales} price /><Table title="Расходы" ops={data.expenses} /></>}
    </>
  );
}
