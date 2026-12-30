import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  root: "website",
  publicDir: false,
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build: {
    outDir: "../public/site",
    emptyOutDir: true,
    target: "es2020",
    assetsDir: "web-assets",
  },
});
