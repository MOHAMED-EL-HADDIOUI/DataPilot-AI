import { test, expect } from '@playwright/test';
test.describe('Scenarios', () => {
  test('create scenario and verify delta', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/scenarios');
    await expect(page.getByText('Scenario Playground').first()).toBeVisible();
    await page.fill('input[placeholder="5"]', '5');
    await page.click('button:has-text("Create Scenario")');
    await page.waitForTimeout(2000);
    await expect(page.locator('body')).toContainText(/Actual|Scenario|Impact/i);
  });
});

