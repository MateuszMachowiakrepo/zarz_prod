import { defineConfig, devices } from "@playwright/test";

// Testy działają na uruchomionej aplikacji (docker compose up).
// E2E_CHANNEL=chrome używa zainstalowanego Chrome zamiast przeglądarki Playwright.
const channel = process.env.E2E_CHANNEL;

export default defineConfig({
  testDir: "e2e",
  forbidOnly: Boolean(process.env.CI),
  reporter: "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    locale: "pl-PL",
    timezoneId: "Europe/Warsaw",
    channel,
    trace: "retain-on-failure",
  },
  projects: [
    { name: "komputer", use: { ...devices["Desktop Chrome"], channel } },
    { name: "telefon", use: { ...devices["Pixel 7"], channel } },
  ],
});
