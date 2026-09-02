import { test, expect } from '@playwright/test';
test.describe('Brief', () => {
  test('generate brief with sections', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/brief');
    await expect(page.getByText('Executive Brief').first()).toBeVisible();
    await page.click('button:has-text("Refresh")');
    await page.waitForTimeout(4000);
    await expect(page.locator('body')).toContainText(/Executive summary|KPI movement/i);
  });
});

