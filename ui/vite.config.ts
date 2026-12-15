import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({ plugins: [react()], build: { outDir: "dist" },
  server: { proxy: { "/alerts": "http://127.0.0.1:8000", "/investigate": "http://127.0.0.1:8000", "/feedback": "http://127.0.0.1:8000", "/api": "http://127.0.0.1:8000" } } });
