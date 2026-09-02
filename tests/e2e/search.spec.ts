import { test, expect } from '@playwright/test';
test.describe('Search', () => {
  test('Ctrl+K search', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.keyboard.press('Control+K');
    await page.waitForTimeout(1000);
    await expect(page.locator('body')).toContainText(/Search|Command/i);
    await page.fill('input[placeholder*="Search"]', 'revenue');
    await page.waitForTimeout(1500);
    await expect(page.locator('body')).toContainText(/dataset|Revenue/i);
  });
});
