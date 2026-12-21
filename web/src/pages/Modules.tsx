// Реестр модулей — из manifest.json каждого модуля (GET /api/modules).
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Module } from "../lib/types";

export function Modules() {
  const [mods, setMods] = useState<Module[]>([]);
  useEffect(() => { api.modules().then(setMods); }, []);
  return (
    <div className="mods">
      {mods.map((m) => (
        <div className="card" key={m.id}>
          <b>{m.name}</b> <small>{m.id} {m.version}{m.depends.length ? ` · зависит от: ${m.depends.join(", ")}` : ""}</small>
          <p>{m.summary}</p>
          <small>API: {m.api.join(" · ")}</small>
          <p><small>Дальше: {m.next.join("; ")}</small></p>
        </div>
      ))}
    </div>
  );
}
