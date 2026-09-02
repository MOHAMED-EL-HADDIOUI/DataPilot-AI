import { test, expect } from '@playwright/test';
test.describe('Saved Analyses', () => {
  test('chat save and rerun', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    let dialogMessage = '';
    page.on('dialog', async d => { dialogMessage = d.message(); await d.accept(); });
    await page.fill('textarea[placeholder*="Ask:"]', 'Show monthly revenue');
    await page.press('textarea[placeholder*="Ask:"]', 'Enter');
    // Assistant response renders the SQL card with its Save control
    await expect(page.locator('button:has-text("Save")').first()).toBeVisible({ timeout: 30000 });
    await page.click('button:has-text("Save")');
    await expect(page.locator('button:has-text("Saved")').first()).toBeVisible({ timeout: 10000 });
    await page.goto('/analyses');
    await expect(page.getByText('Saved Analyses').first()).toBeVisible();
    await expect(page.locator('body')).toContainText(/Analysis|Monthly/i);
    // Rerun the saved analysis — result is confirmed via a native dialog
    await page.locator('button:has-text("Rerun")').first().click();
    await expect.poll(() => dialogMessage, { timeout: 30000 }).toMatch(/Reran:/);
  });
});

