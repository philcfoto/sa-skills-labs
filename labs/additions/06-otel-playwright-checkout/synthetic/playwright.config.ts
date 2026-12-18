import { defineConfig, devices } from "@playwright/test";

const PORT = Number(process.env.PORT ?? 8000);

export default defineConfig({
  testDir: "./tests",
  timeout: 30_000,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: "retain-on-failure",       // full trace viewer artefact when a journey breaks
    screenshot: "only-on-failure",
    video: process.env.CI ? "retain-on-failure" : "off", // needs Playwright's ffmpeg (installed in CI)
    // Use a locally installed Chrome if CHROME_PATH is set; otherwise Playwright's bundled Chromium.
    launchOptions: process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {},
  },
  projects: [
    { name: "desktop-chrome", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile-viewport", use: { ...devices["Desktop Chrome"], viewport: { width: 390, height: 844 }, isMobile: false } },
  ],
  webServer: {
    command: `cd .. && python -m uvicorn service.main:app --port ${PORT}`,
    url: `http://localhost:${PORT}/health`,
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
