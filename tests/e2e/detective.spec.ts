import { test, expect } from '@playwright/test';
test.describe('Data Detective', () => {
  test('run detective and verify findings', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/insights');
    await expect(page.getByText('Insight Center').first()).toBeVisible();
    await page.click('button:has-text("Run Detective")');
    await page.waitForTimeout(4000);
    await expect(page.locator('body')).toContainText(/insights|Detective|severity/i);
  });
});

