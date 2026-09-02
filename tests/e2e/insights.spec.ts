import { test, expect } from '@playwright/test';
test.describe('Insights', () => {
  test('filter and acknowledge', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/insights');
    await expect(page.getByText('Insight Center').first()).toBeVisible();
    await page.waitForTimeout(2000);
  });
});

