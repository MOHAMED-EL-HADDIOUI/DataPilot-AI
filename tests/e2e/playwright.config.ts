import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './',
  timeout: 30000,
  // Limit parallelism: the local API is a single uvicorn process (sync bcrypt
  // on the event loop), so CPU-count workers make auth requests queue.
  workers: process.env.CI ? 1 : 2,
  webServer: [
    { command: 'npm run dev', cwd: '../../apps/web', port: 3000, reuseExistingServer: true },
  ],
  use: { baseURL: 'http://localhost:3000', trace: 'on-first-retry' },
});
