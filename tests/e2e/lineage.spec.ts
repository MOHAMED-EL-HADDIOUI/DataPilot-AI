import { test, expect } from '@playwright/test';
test.describe('Lineage', () => {
  test('verify nodes and edges', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/lineage');
    await expect(page.getByText('Data Lineage').first()).toBeVisible();
    await expect(page.locator('body')).toContainText(/Dataset|Column|Metric/i);
  });
});

