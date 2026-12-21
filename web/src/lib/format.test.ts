import { describe, expect, it } from "vitest";
import { query } from "./api";
import { fmt, nextSort, rowClass, sortRows } from "./format";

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
