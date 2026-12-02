import { defineConfig, devices } from "@playwright/test";

// The e2e suite runs against the Vite dev server. Every API call is mocked in
// the spec, so no backend is required. Binding the host explicitly (instead of
// Vite's default "localhost") keeps the URL Playwright polls identical to the
// baseURL on machines where localhost resolves to ::1 first.
const HOST = "127.0.0.1";
const PORT = 5173;

export default defineConfig({
  testDir: "./e2e",
  // One stateful session mock per test; parallel workers would only duplicate
  // the same browser work and make failures harder to read.
  fullyParallel: false,
  workers: 1,
  timeout: 30_000,
  expect: { timeout: 7_000 },
  reporter: [["list"]],
  use: {
    baseURL: `http://${HOST}:${PORT}`,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `npm run dev -- --host ${HOST} --port ${PORT} --strictPort`,
    url: `http://${HOST}:${PORT}`,
    // Local single-user project: an already-running dev server is fine to use.
    reuseExistingServer: true,
    timeout: 120_000,
  },
});
