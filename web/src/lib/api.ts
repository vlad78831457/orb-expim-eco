// Клиент API: один на все модули; страницы не знают про fetch.
import type { CatalogRow, Efficiency, Explain, Issue, Module } from "./types";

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
    req<{ ok: boolean }>("/api/catalog/link", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mp, mp_id, sku }) }),
  modules: () => req<Module[]>("/api/modules"),
};
