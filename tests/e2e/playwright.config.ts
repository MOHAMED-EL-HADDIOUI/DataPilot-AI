import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './',
  timeout: 30000,
  webServer: [
    { command: 'npm run dev', cwd: '../../apps/web', port: 3000, reuseExistingServer: true },
  ],
  use: { baseURL: 'http://localhost:3000', trace: 'on-first-retry' },
});
