import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Existing offline shell stays untouched. The event application is a separate, same-origin entry.
export default defineConfig({
  base: "/events/",
  publicDir: false,
  plugins: [react()],
  build: { outDir: "public/events", emptyOutDir: true, target: "es2020" },
  server: { proxy: { "/api": "http://127.0.0.1:8000", "/brand": "http://127.0.0.1:8000" } },
});
