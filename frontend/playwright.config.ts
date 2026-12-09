import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  workers: 1,
  use: {
    baseURL: 'http://localhost:5173',
    launchOptions: process.env.CHROMIUM_EXECUTABLE ? {
      executablePath: process.env.CHROMIUM_EXECUTABLE,
      args: ['--no-sandbox', '--disable-dev-shm-usage'],
    } : {},
  },
  webServer: [
    {command: 'python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000', cwd: '..', url: 'http://localhost:8000/api/health', reuseExistingServer: !process.env.CI},
    {command: 'npm run dev -- --host localhost --port 5173 --strictPort', url: 'http://localhost:5173', reuseExistingServer: !process.env.CI},
  ],
});
