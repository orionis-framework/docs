import { defineConfig } from '@playwright/test';

const preview = 'http://127.0.0.1:4361';
const baseURL = process.env.DOCS_BASE_URL || preview;

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.mjs',
  reporter: 'list',
  retries: 0,
  workers: 2,
  timeout: 45000,
  expect: { timeout: 15000 },
  use: { baseURL, trace: 'retain-on-failure' },
  projects: ['chromium', 'firefox', 'webkit'].map((browserName) => ({
    name: browserName,
    use: { browserName },
  })),
  webServer:
    baseURL === preview
      ? {
          command: 'python -m http.server 4361 --bind 127.0.0.1 --directory dist',
          url: preview + '/en/getting-started/',
          reuseExistingServer: false,
        }
      : undefined,
});
