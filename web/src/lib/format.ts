// Чистые функции представления — покрыты тестами (format.test.ts).
import type { EfficiencyRow } from "./types";

export const fmt = (v: unknown): string =>
  typeof v === "number" ? v.toLocaleString("ru-RU", { maximumFractionDigits: 1 }) : v == null ? "—" : String(v);

export const rowClass = (r: Pick<EfficiencyRow, "status">): string =>
  r.status === "убыток" ? "loss" : r.status === "низкая маржа" ? "low" : r.status === "нет себестоимости" ? "nocost" : "";

export type Sort<K extends string> = { key: K; dir: 1 | -1 };

export function sortRows<T extends Record<string, unknown>>(rows: T[], s: Sort<keyof T & string>): T[] {
  const v = (x: unknown) => (x == null ? -Infinity : x);
  return [...rows].sort((a, b) => {
    const x = v(a[s.key]), y = v(b[s.key]);
    return (x > y ? 1 : x < y ? -1 : 0) * s.dir;
  });
}

export const nextSort = <K extends string>(s: Sort<K>, key: K): Sort<K> => ({ key, dir: s.key === key ? (-s.dir as 1 | -1) : 1 });

export const stockClass = (status: string): string =>
  status === "нет в наличии" || status === "кончается" ? "loss" : status === "залежался" ? "low" : "";

/** Задачи по ролям: открытые сверху, новые раньше старых. */
export function byRole<T extends { role: string; status: string; id: number }>(tasks: T[], roles: string[]): Record<string, T[]> {
  const out: Record<string, T[]> = Object.fromEntries(roles.map((r) => [r, []]));
  for (const t of tasks) (out[t.role] ??= []).push(t);
  for (const r in out) out[r].sort((a, b) => (a.status === b.status ? b.id - a.id : a.status === "open" ? -1 : 1));
  return out;
}

/** Ширина полосы в процентах от максимума (для отрицательных — по модулю). */
export const bar = (v: number, max: number): number => (max ? Math.round((Math.abs(v) / max) * 100) : 0);

export const rub = (v: number | null | undefined): string => (v == null ? "—" : `${fmt(v)} ₽`);
