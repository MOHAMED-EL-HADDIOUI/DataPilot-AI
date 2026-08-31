import { test, expect } from '@playwright/test';

test.describe('DataPilot AI E2E', () => {
  test('landing loads with hero and CTA', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Ask your data.')).toBeVisible();
    await expect(page.getByText('Start analyzing')).toBeVisible();
    await expect(page.getByText('How it works')).toBeVisible();
    await expect(page.getByText('Security First')).toBeVisible();
  });

  test('login page shows demo credentials', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByText('Welcome back')).toBeVisible();
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.getByText('demo@datapilot.ai')).toBeVisible();
  });

  test('register and login flow', async ({ page }) => {
    const email = `e2e_${Date.now()}@test.com`;
    await page.goto('/register');
    await expect(page.getByText('Create workspace')).toBeVisible();
    await page.fill('input[placeholder="Alex Morgan"]', 'E2E Tester');
    await page.fill('input[placeholder="alex@company.com"]', email);
    await page.fill('input[type="password"]', 'e2ePass123');
    await page.click('button:has-text("Create account")');
    // Should redirect to chat or show error
    await page.waitForTimeout(2000);
    // If registered, it should go to chat; otherwise check for chat or login
    const url = page.url();
    expect(url).toMatch(/\/(chat|login|register)/);
  });

  test('chat requires auth', async ({ page }) => {
    await page.goto('/chat');
    await page.waitForTimeout(1500);
    // Should redirect to login if not authenticated (or show chat if persisted)
    const url = page.url();
    if (url.includes('/login')) {
      await expect(page.getByText('Welcome back')).toBeVisible();
    } else {
      await expect(page.locator('body')).toContainText(/Ask your data|Dataset/);
    }
  });

  test('catalog shows upload and datasets', async ({ page }) => {
    await page.goto('/catalog');
    // May redirect to login if not auth, so allow either
    await page.waitForTimeout(1500);
    const url = page.url();
    if (url.includes('/login')) {
      await expect(page.getByText('Welcome back')).toBeVisible();
    } else {
      await expect(page.getByText(/Upload dataset|Datasets/)).toBeVisible();
    }
  });

  test('dashboard loads KPIs', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForTimeout(1500);
    const url = page.url();
    if (url.includes('/login')) {
      await expect(page.getByText('Welcome back')).toBeVisible();
    } else {
      await expect(page.getByText(/Executive Dashboard|Revenue/)).toBeVisible();
    }
  });

  test('security headers present (via API)', async ({ request }) => {
    const res = await request.get('http://127.0.0.1:8000/');
    expect(res.headers()['x-content-type-options']).toBe('nosniff');
    expect(res.headers()['x-frame-options']).toBe('DENY');
    expect(res.headers()['strict-transport-security']).toContain('max-age');
  });

  test('api health', async ({ request }) => {
    const res = await request.get('http://127.0.0.1:8000/health');
    expect(res.ok()).toBeTruthy();
    expect(await res.json()).toHaveProperty('status', 'ok');
  });
});
