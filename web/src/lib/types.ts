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

export interface StockRow {
  sku: string; name: string; mp: Mp; stock: number; by_warehouse: Record<string, number>;
  per_day: number; days_left: number | null; reorder_qty: number; stock_value: number | null;
  status: "нет в наличии" | "кончается" | "залежался" | "норма";
}
export interface Inventory { rows: StockRow[]; total: { stock: number; value: number; running_out: number; overstock: number } }

export type Role = "analyst" | "sales" | "buyer";
export interface Task {
  id: number; role: Role; title: string; sku: string | null; rule: string; results: string[];
  status: "open" | "done"; result: string | null; note: string | null; parent_id: number | null; created_at: string | null;
}
export interface Tasks { roles: Record<Role, string>; tasks: Task[] }

export interface Money { revenue: number; cogs: number; commission: number; logistics: number; ads: number; expenses: number; profit: number; margin_pct: number | null }
export interface FinRow extends Money { sku: string; name: string; mp: Mp; qty: number; short_qty: number }
export interface StockLot { sku: string; name: string; lot: string; day: string; left: number; unit_cost: number; value: number }
export interface Summary {
  total: Money & { stock_value: number };
  rows: FinRow[]; by_product: (Money & { sku: string })[]; by_mp: (Money & { mp: Mp })[];
  expenses: { kind: string; name: string; amount: number; share_pct: number | null }[];
  stock: StockLot[]; problems: string[];
}
export interface Op { day: string; kind: string; sku: string; name?: string; mp: Mp | null; qty: number; amount: number; price?: number | null; source: string; versions?: number }
export interface Alloc { sale_source: string; sale_day: string; sku: string; mp: Mp; lot_source: string | null; lot_day: string | null; qty: number; unit_cost: number | null; cost: number | null }
export interface Detail { sales: Op[]; fifo: Alloc[]; expenses: Op[]; formula: { revenue: number; cogs: number; expenses: number; profit: number; text: string } }
export interface Operations { receipts: Op[]; sales: Op[]; expenses: Op[] }
