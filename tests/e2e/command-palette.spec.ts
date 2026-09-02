import { test, expect } from '@playwright/test';
test.describe('Command Palette', () => {
  test('Ctrl+K opens palette with commands', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.keyboard.press('Control+K');
    await page.waitForTimeout(1000);
    await expect(page.locator('body')).toContainText(/Ask DataPilot|Create dashboard/i);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(500);
  });
});
