import { test, expect } from '@playwright/test';
test.describe('Copilot', () => {
  test('copilot workspace loads and responds', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/copilot');
    await expect(page.locator('body')).toContainText(/Copilot|DataPilot Copilot/i);
    await expect(page.locator('body')).toContainText(/Context|Dataset/i);
    await page.fill('textarea[placeholder*="Ask a follow-up"]', 'Why did revenue fall?');
    await page.press('textarea[placeholder*="Ask a follow-up"]', 'Enter');
    // Send button is icon-only — Enter submits; poll for the response to render
    await expect.poll(async () => (await page.locator('body').textContent()) ?? '', { timeout: 30000 }).toMatch(/Trust|Evidence|revenue/i);
  });
});
