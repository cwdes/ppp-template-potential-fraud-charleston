import { defineConfig, devices } from '@playwright/test';

// By default these run on the bare page (index.html here). SITE=http://localhost:4321 npm run e2e runs them on the
// website itself, with a few more checks that only make sense there. CHROMIUM=/path uses an installed browser.
const site = process.env.SITE;
const launchOptions = process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {};

export default defineConfig({
  testDir: 'e2e',
  use: { baseURL: site ?? 'http://localhost:5179', launchOptions },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'phone', use: { ...devices['Pixel 7'] } },
  ],
  webServer: site ? undefined : { command: 'npx vite --port 5179 --strictPort', url: 'http://localhost:5179/assets/ppp/' },
});
