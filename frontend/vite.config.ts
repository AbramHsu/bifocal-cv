import { configDefaults, defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
  },
  test: {
    environment: "jsdom",
    // Playwright specs in e2e/ are not Vitest tests; keep `npm run test` to the
    // unit/component suite under src/.
    exclude: [...configDefaults.exclude, "e2e/**"],
  },
});
