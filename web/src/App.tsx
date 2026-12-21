import { useState } from "react";
import { Catalog } from "./pages/Catalog";
import { Efficiency } from "./pages/Efficiency";
import { Inventory } from "./pages/Inventory";
import { Modules } from "./pages/Modules";
import { Tasks } from "./pages/Tasks";

// Страница на модуль; новый модуль — новая вкладка.
const PAGES = {
  efficiency: ["Эффективность", Efficiency], inventory: ["Склад", Inventory], tasks: ["Задачи", Tasks],
  catalog: ["Каталог", Catalog], modules: ["Модули", Modules],
} as const;
type Page = keyof typeof PAGES;

export function App() {
  const [page, setPage] = useState<Page>("efficiency");
  const Comp = PAGES[page][1];
  return (
    <>
      <header>
        <h1>EXPIM</h1>
        <nav>{(Object.keys(PAGES) as Page[]).map((p) => <button key={p} className={p === page ? "on" : ""} onClick={() => setPage(p)}>{PAGES[p][0]}</button>)}</nav>
        <a href="/docs">API</a>
      </header>
      <main><Comp /></main>
    </>
  );
}
