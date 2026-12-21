import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// dev: npm run dev → /api проксируется на api:8000; в контейнере то же делает nginx (web/nginx.conf).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": process.env.EXPIM_API ?? "http://localhost:8000" } },
});
