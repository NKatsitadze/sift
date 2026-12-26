import { defineConfig, devices } from '@playwright/test';

/** Needs nothing but a build: no database, no keys. */
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  workers: 4,
  timeout: 30_000,
  reporter: 'line',
  use: { baseURL: 'http://localhost:3200', screenshot: 'only-on-failure', timezoneId: 'Asia/Tbilisi' },
  webServer: { command: 'npx next start -p 3200', url: 'http://localhost:3200', reuseExistingServer: true },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'phone', use: { ...devices['Pixel 7'] } },
  ],
});
