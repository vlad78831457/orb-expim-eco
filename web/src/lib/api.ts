// Клиент API: один на все модули; страницы не знают про fetch.
import type { CatalogRow, Detail, Efficiency, Explain, Inventory, Issue, Module, Operations, Summary, Task, Tasks } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init);
  if (!r.ok) throw new Error(`${r.status}: ${(await r.json().catch(() => ({}))).detail ?? r.statusText}`);
  return r.json() as Promise<T>;
}

export interface Filter { mp?: string; from?: string; to?: string; byMp: boolean }

export function query(f: Filter): string {
  const p = new URLSearchParams();
  if (f.mp) p.set("mp", f.mp);
  if (f.from) p.set("from", f.from);
  if (f.to) p.set("to", f.to);
  p.set("by_mp", String(f.byMp));
  return p.toString();
}

export const api = {
  efficiency: (f: Filter) => req<Efficiency>(`/api/products/efficiency?${query(f)}`),
  csvUrl: (f: Filter) => `/api/products/efficiency.csv?${query(f)}`,
  explain: (sku: string, mp?: string) => req<Explain>(`/api/products/${encodeURIComponent(sku)}/explain${mp ? `?mp=${mp}` : ""}`),
  catalog: () => req<CatalogRow[]>("/api/catalog"),
  issues: () => req<Issue[]>("/api/catalog/issues"),
  link: (mp: string, mp_id: string, sku: string) =>
    req<{ ok: boolean }>("/api/catalog/link", json({ mp, mp_id, sku })),
  modules: () => req<Module[]>("/api/modules"),
  summary: (f: Filter) => req<Summary>(`/api/finance/summary?${query(f)}`),
  detail: (f: Filter, sku?: string, mp?: string) => req<Detail>(`/api/finance/detail?${query({ ...f, mp: mp ?? f.mp })}${sku ? `&sku=${encodeURIComponent(sku)}` : ""}`),
  operations: (f: Filter) => req<Operations>(`/api/finance/operations?${query(f)}`),
  addReceipt: (b: { day: string; sku: string; name?: string; qty: number; price: number }) => req<Summary["total"]>("/api/finance/receipts", json(b)),
  addSale: (b: { day: string; mp: string; sku: string; qty: number; price: number; commission: number; logistics: number; ads: number }) =>
    req<Summary["total"]>("/api/finance/sales", json(b)),
  inventory: (mp?: string) => req<Inventory>(`/api/inventory${mp ? `?mp=${mp}` : ""}`),
  tasks: () => req<Tasks>("/api/automation/tasks"),
  done: (id: number, result?: string, note?: string) => req<{ task: Task; next: Task[] }>(`/api/automation/tasks/${id}/done`, json({ result, note })),
  newProduct: (sku: string, name: string) => req<{ sku: string; missing_on: string[] }>("/api/catalog/products", json({ sku, name })),
  signals: () => req<Record<string, number>>("/api/automation/signals", { method: "POST" }),
};

function json(body: unknown): RequestInit {
  return { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}
