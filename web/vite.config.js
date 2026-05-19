import { defineConfig } from "vite";
import { resolve } from "path";

export default defineConfig({
  root: ".",
  base: "./",
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
  publicDir: resolve(__dirname, "../themes"),
  test: {
    environment: "node",
  },
});
