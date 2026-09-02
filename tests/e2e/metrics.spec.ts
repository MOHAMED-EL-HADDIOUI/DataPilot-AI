import { test, expect } from '@playwright/test';
test.describe('Metrics', () => {
  test('create metric and version', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/metrics');
    await expect(page.getByText('Semantic Layer').first()).toBeVisible();
    await page.click('button:has-text("New Metric")');
    await page.fill('input[placeholder="Revenue"]', 'E2E Metric');
    await page.fill('input[placeholder="SUM(orders.amount)"]', 'SUM(amount)');
    await page.click('button:has-text("Create")');
    await page.waitForTimeout(1500);
    await expect(page.getByText('E2E Metric').first()).toBeVisible();
  });
});
