import { test, expect } from '@playwright/test';
test.describe('Data Quality', () => {
  test('view health and run scan', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/data-quality');
    await expect(page.getByText('Data Quality').first()).toBeVisible();
    await page.click('button:has-text("Scan")');
    await page.waitForTimeout(3000);
    await expect(page.locator('body')).toContainText(/Health|Freshness/i);
  });
});
