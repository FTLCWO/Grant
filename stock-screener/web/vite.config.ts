import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// base "./" so the built site works from any sub-path (e.g. /<repo>/value-screener/).
export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  build: { outDir: process.env.OUT_DIR ?? "dist", emptyOutDir: true },
});
