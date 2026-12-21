// Сводка собственника (модуль finance): сколько заработали, какие товары приносят прибыль, где расходы,
// сколько денег в остатках, из каких операций сложилась цифра. Ввод поступления и продажи — с пересчётом.
import { useEffect, useState } from "react";
import { api, type Filter } from "../lib/api";
import { bar, fmt, rub } from "../lib/format";
import type { Detail, Summary as Data } from "../lib/types";

const today = "2026-12-08";

export function Summary() {
  const [f, setF] = useState<Filter>({ byMp: true });
  const [data, setData] = useState<Data | null>(null);
  const [detail, setDetail] = useState<{ title: string; d: Detail } | null>(null);
  const [msg, setMsg] = useState("");
  const load = () => api.summary(f).then(setData, (e) => setMsg(String(e)));
  useEffect(() => { load(); setDetail(null); }, [f]);  // другой фильтр — старая детализация уже не про эти цифры

  const open = (title: string, sku?: string, mp?: string) =>
    api.detail(f, sku, mp).then((d) => { setDetail({ title, d }); setTimeout(() => document.getElementById("detail")?.scrollIntoView({ behavior: "smooth" }), 50); });

  if (!data) return <p>{msg || "Загрузка…"}</p>;
  const t = data.total;
  const maxProfit = Math.max(...data.rows.map((r) => Math.abs(r.profit)), 1);
  const maxExp = Math.max(...data.expenses.map((e) => e.amount), 1);
  return (
    <>
      <div className="bar">
        <label>с <input type="date" value={f.from ?? ""} onChange={(e) => setF({ ...f, from: e.target.value || undefined })} /></label>
        <label>по <input type="date" value={f.to ?? ""} onChange={(e) => setF({ ...f, to: e.target.value || undefined })} /></label>
        <label>Площадка <select value={f.mp ?? ""} onChange={(e) => setF({ ...f, mp: e.target.value || undefined })}>
          <option value="">все</option><option value="ozon">Ozon</option><option value="wb">WB</option></select></label>
        <small>Клик по любой цифре или строке — из каких операций она сложилась.</small>
      </div>
      {msg && <p className="msg">{msg}</p>}
      {data.problems.length > 0 && <div className="card warn"><b>Требует внимания</b><ul>{data.problems.map((p) => <li key={p}>{p}</li>)}</ul></div>}

      <div className="tiles">
        {([["Заработали (прибыль)", rub(t.profit), "big"], ["Выручка", rub(t.revenue), ""], ["Маржа", t.margin_pct == null ? "—" : `${fmt(t.margin_pct)} %`, ""],
           ["Себестоимость (FIFO)", rub(t.cogs), ""], ["Расходы площадок", rub(t.expenses), ""]] as const).map(([n, v, c]) =>
          <div className={`tile click ${c}`} key={n} onClick={() => open(`Все продажи${f.mp ? ` · ${f.mp}` : ""}`)}>{n}<b>{v}</b></div>)}
        <div className="tile">В товарных остатках<b>{rub(t.stock_value)}</b></div>
      </div>

      <div className="grid2">
        <div className="card">
          <h3>Какие товары приносят прибыль</h3>
          <table className="fin">
            <thead><tr><th>Товар</th><th>Площадка</th><th>Шт</th><th>Выручка</th><th>Себест.</th><th>Расходы</th><th>Прибыль</th><th>Маржа</th><th></th></tr></thead>
            <tbody>{data.rows.map((r) => (
              <tr key={r.sku + r.mp} className={r.profit < 0 ? "loss click" : "click"} onClick={() => open(`${r.name} · ${r.mp}`, r.sku, r.mp)}>
                <td>{r.name}{r.short_qty ? " ⚠" : ""}</td><td>{r.mp}</td><td>{r.qty}</td><td>{fmt(r.revenue)}</td><td>{fmt(r.cogs)}</td>
                <td>{fmt(r.expenses)}</td><td><b>{fmt(r.profit)}</b></td><td>{r.margin_pct == null ? "—" : `${fmt(r.margin_pct)} %`}</td>
                <td className="barcell"><span className={r.profit < 0 ? "barneg" : "barpos"} style={{ width: `${bar(r.profit, maxProfit)}%` }} /></td>
              </tr>))}
            </tbody>
          </table>
          <p className="split">
            {data.by_product.map((p) => <span key={p.sku}>{data.rows.find((r) => r.sku === p.sku)?.name ?? p.sku}: <b>{rub(p.profit)}</b></span>)}
            {data.by_mp.map((m) => <span key={m.mp}>{m.mp}: <b>{rub(m.profit)}</b></span>)}
          </p>
        </div>
        <div className="card">
          <h3>Где расходы</h3>
          {data.expenses.map((e) => (
            <div className="hbar" key={e.kind}><span>{e.name}</span><i style={{ width: `${bar(e.amount, maxExp)}%` }} /><b>{rub(e.amount)}</b><small>{e.share_pct == null ? "" : `${fmt(e.share_pct)} %`}</small></div>))}
          <table className="fin small">
            <thead><tr><th>Товар</th><th>Площадка</th><th>Комиссия</th><th>Логистика</th><th>Реклама</th><th>% выручки</th></tr></thead>
            <tbody>{[...data.rows].sort((a, b) => b.expenses - a.expenses).map((r) => (
              <tr key={r.sku + r.mp}><td>{r.name}</td><td>{r.mp}</td><td>{fmt(r.commission)}</td><td>{fmt(r.logistics)}</td><td>{fmt(r.ads)}</td>
                <td>{r.revenue ? `${fmt((100 * r.expenses) / r.revenue)} %` : "—"}</td></tr>))}
            </tbody>
          </table>
          <h3>Деньги в остатках — {rub(t.stock_value)}</h3>
          <table className="fin small">
            <thead><tr><th>Товар</th><th>Партия от</th><th>Осталось</th><th>Цена закупки</th><th>Сумма</th></tr></thead>
            <tbody>{data.stock.map((s) => <tr key={s.lot}><td>{s.name}</td><td>{s.day}</td><td>{s.left}</td><td>{fmt(s.unit_cost)}</td><td>{fmt(s.value)}</td></tr>)}</tbody>
          </table>
        </div>
      </div>

      {detail && <DetailCard title={detail.title} d={detail.d} />}
      <Forms onDone={(m) => { setMsg(m); load(); }} />
    </>
  );
}

function DetailCard({ title, d }: { title: string; d: Detail }) {
  return (
    <div className="card" id="detail">
      <h3>Из чего сложилось: {title}</h3>
      <p className="formula">{d.formula.text} = <b>{rub(d.formula.profit)}</b></p>
      <div className="grid3">
        <div><h4>Продажи → выручка {rub(d.formula.revenue)}</h4>
          <table className="fin small"><thead><tr><th>Дата</th><th>Товар</th><th>Площ.</th><th>Шт</th><th>Сумма</th><th>Источник</th></tr></thead>
            <tbody>{d.sales.map((s) => <tr key={s.source}><td>{s.day}</td><td>{s.sku}</td><td>{s.mp}</td><td>{s.kind === "return" ? -s.qty : s.qty}</td>
              <td>{fmt(s.kind === "return" ? -s.amount : s.amount)}</td><td><small>{s.source}{s.versions && s.versions > 1 ? ` (версий: ${s.versions})` : ""}</small></td></tr>)}</tbody></table></div>
        <div><h4>FIFO: продажа ← партия → себестоимость {rub(d.formula.cogs)}</h4>
          <table className="fin small"><thead><tr><th>Продажа</th><th>Партия от</th><th>Шт</th><th>Цена</th><th>Сумма</th></tr></thead>
            <tbody>{d.fifo.map((a, i) => <tr key={i} className={a.lot_source ? "" : "loss"}><td>{a.sale_day} · {a.mp}</td><td>{a.lot_day ?? "не хватило"}</td>
              <td>{a.qty}</td><td>{fmt(a.unit_cost)}</td><td>{fmt(a.cost)}</td></tr>)}</tbody></table></div>
        <div><h4>Расходы {rub(d.formula.expenses)}</h4>
          <table className="fin small"><thead><tr><th>Дата</th><th>Вид</th><th>Товар</th><th>Площ.</th><th>Сумма</th></tr></thead>
            <tbody>{d.expenses.map((e) => <tr key={e.source}><td>{e.day}</td><td>{({ commission: "комиссия", logistics: "логистика", ads: "реклама" } as Record<string, string>)[e.kind]}</td>
              <td>{e.sku}</td><td>{e.mp}</td><td>{fmt(e.amount)}</td></tr>)}</tbody></table></div>
      </div>
    </div>
  );
}

function Forms({ onDone }: { onDone: (msg: string) => void }) {
  const [r, setR] = useState({ day: today, sku: "A", name: "", qty: 1, price: 900 });
  const [s, setS] = useState({ day: today, mp: "wb", sku: "B", qty: 1, price: 1300, commission: 130, logistics: 60, ads: 0 });
  const num = (v: string) => Number(v.replace(",", "."));
  const fail = (e: unknown) => onDone(String(e));
  return (
    <div className="grid2">
      <div className="card"><h3>Новое поступление</h3>
        <div className="form">
          <input type="date" value={r.day} onChange={(e) => setR({ ...r, day: e.target.value })} />
          <input placeholder="товар (артикул)" value={r.sku} onChange={(e) => setR({ ...r, sku: e.target.value })} />
          <input placeholder="название — для нового" value={r.name} onChange={(e) => setR({ ...r, name: e.target.value })} />
          <label>шт <input type="number" value={r.qty} onChange={(e) => setR({ ...r, qty: num(e.target.value) })} /></label>
          <label>цена <input type="number" value={r.price} onChange={(e) => setR({ ...r, price: num(e.target.value) })} /></label>
          <button onClick={() => api.addReceipt({ ...r, name: r.name || undefined }).then((t) => onDone(`Поступление учтено. Прибыль ${rub(t.profit)}, в остатках ${rub(t.stock_value)}`), fail)}>добавить</button>
        </div></div>
      <div className="card"><h3>Новая продажа</h3>
        <div className="form">
          <input type="date" value={s.day} onChange={(e) => setS({ ...s, day: e.target.value })} />
          <select value={s.mp} onChange={(e) => setS({ ...s, mp: e.target.value })}><option value="ozon">Ozon</option><option value="wb">WB</option></select>
          <input placeholder="товар (артикул)" value={s.sku} onChange={(e) => setS({ ...s, sku: e.target.value })} />
          {(["qty", "price", "commission", "logistics", "ads"] as const).map((k) => (
            <label key={k}>{{ qty: "шт", price: "цена", commission: "комиссия", logistics: "логистика", ads: "реклама" }[k]}{" "}
              <input type="number" value={s[k]} onChange={(e) => setS({ ...s, [k]: num(e.target.value) })} /></label>))}
          <button onClick={() => api.addSale(s).then((t) => onDone(`Продажа учтена. Прибыль ${rub(t.profit)}, в остатках ${rub(t.stock_value)}`), fail)}>добавить</button>
        </div></div>
    </div>
  );
}
