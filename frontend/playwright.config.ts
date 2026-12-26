import { defineConfig, devices } from "@playwright/test";

const SITE = "http://localhost:3100";
const BACKEND = "http://localhost:8126";
const DATABASE = "twiggy_e2e";

/** Runs the built site against the real backend and its own database. */
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  timeout: 20_000,
  forbidOnly: !!process.env.CI,
  use: { baseURL: SITE, actionTimeout: 5_000, trace: "retain-on-failure" },
  projects: [
    {
      name: "desktop",
      use: { ...devices["Desktop Chrome"], channel: "chrome" },
    },
    { name: "phone", use: { ...devices["Pixel 7"], channel: "chrome" } },
  ],
  webServer: [
    {
      command: `createdb ${DATABASE}; uv run sh -c "alembic upgrade head && python -m twiggy.seed && uvicorn tests.browser_app:app --port ${new URL(BACKEND).port}"`,
      cwd: "../backend",
      env: {
        PLACED_SECONDS: "4",
        ACCEPTED_SECONDS: "4",
        PREPARING_SECONDS: "1",
        OUT_FOR_DELIVERY_SECONDS: "1",
        DATABASE_URL:
          process.env.E2E_DATABASE_URL ?? `postgresql:///${DATABASE}`,
      },
      url: `${BACKEND}/healthz`,
    },
    {
      command: `npm run build && npm start -- --port ${new URL(SITE).port}`,
      env: { NEXT_PUBLIC_API_URL: BACKEND },
      url: SITE,
      timeout: 120_000,
    },
  ],
});
