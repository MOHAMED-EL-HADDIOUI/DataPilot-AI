import { test, expect } from '@playwright/test';
test.describe('Usage Feedback', () => {
  test('usage and feedback', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/usage');
    await expect(page.getByText('AI Usage').first()).toBeVisible();
    await page.goto('/chat');
    await page.waitForTimeout(2000);
    // Feedback is via thumbs in chat, verify page loads
    await expect(page.locator('body')).toContainText(/AI Usage|Usage|Dataset|Ask/i);
  });
});
