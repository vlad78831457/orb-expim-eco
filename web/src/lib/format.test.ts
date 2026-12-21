import { describe, expect, it } from "vitest";
import { query } from "./api";
import { bar, byRole, fmt, nextSort, rowClass, rub, sortRows, stockClass } from "./format";

describe("format", () => {
  it("числа по-русски, пустое — прочерк", () => {
    expect(fmt(1234.56)).toBe((1234.6).toLocaleString("ru-RU"));
    expect(fmt(null)).toBe("—");
  });
  it("строка по статусу", () => {
    expect(rowClass({ status: "убыток" })).toBe("loss");
    expect(rowClass({ status: "норма" })).toBe("");
  });
  it("сортировка: null внизу по возрастанию, повторный клик меняет направление", () => {
    const rows = [{ m: 5 }, { m: null }, { m: -3 }];
    expect(sortRows(rows, { key: "m", dir: 1 }).map((r) => r.m)).toEqual([null, -3, 5]);
    expect(nextSort({ key: "m", dir: 1 }, "m").dir).toBe(-1);
    expect(nextSort({ key: "m", dir: -1 }, "x")).toEqual({ key: "x", dir: 1 });
  });
  it("запрос: пустые фильтры не уходят", () => {
    expect(query({ byMp: true })).toBe("by_mp=true");
    expect(query({ mp: "wb", from: "2026-11-01", byMp: false })).toBe("mp=wb&from=2026-11-01&by_mp=false");
  });
});


describe("склад и задачи", () => {
  it("склад: кончается красным, залежался жёлтым", () => {
    expect(stockClass("кончается")).toBe("loss");
    expect(stockClass("залежался")).toBe("low");
    expect(stockClass("норма")).toBe("");
  });
  it("задачи по ролям: открытые сверху, новые раньше", () => {
    const t = [{ id: 1, role: "buyer", status: "open" }, { id: 2, role: "analyst", status: "done" }, { id: 3, role: "analyst", status: "open" }];
    const g = byRole(t, ["analyst", "sales", "buyer"]);
    expect(g.analyst.map((x) => x.id)).toEqual([3, 2]);
    expect(g.sales).toEqual([]);
  });
});

describe("сводка", () => {
  it("полоса — доля от максимума, убыток по модулю", () => {
    expect(bar(650, 760)).toBe(86);
    expect(bar(-380, 760)).toBe(50);
    expect(bar(5, 0)).toBe(0);
  });
  it("рубли", () => {
    expect(rub(null)).toBe("—");
    expect(rub(1610)).toBe(`${(1610).toLocaleString("ru-RU")} ₽`);
  });
});
