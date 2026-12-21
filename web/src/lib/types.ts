// Типы ответов API — те же поля, что в модулях (modules/*/src/.../api.py).
export type Mp = "ozon" | "wb";

export interface EfficiencyRow {
  sku: string; name: string; mp: Mp | "all";
  sold: number; returned: number; net_qty: number;
  revenue: number; commission: number; logistics: number; cogs: number; unit_cost: number | null;
  margin: number; margin_pct: number | null; roi_pct: number | null;
  status: "нет себестоимости" | "убыток" | "низкая маржа" | "норма";
}
export interface Totals { revenue: number; margin: number; margin_pct: number | null; unprofitable: number }
export interface Efficiency { rows: EfficiencyRow[]; total: Totals }
export interface Explain { sku: string; mp: string | null; rules: string[]; text?: string; source: "rules" | "claude" }

export interface CatalogListing { mp_id: string; article: string; barcodes: string[] }
export interface CatalogRow { sku: string; name: string; listings: Record<Mp, CatalogListing[]>; missing_on: Mp[] }
export interface Issue {
  kind: "не связана" | "нет на площадке"; text: string;
  mp?: Mp; mp_id?: string; article?: string; sku?: string;
  suggest: string | null; why: string | null;
}
export interface Module { id: string; name: string; version: string; summary: string; depends: string[]; api: string[]; next: string[] }
