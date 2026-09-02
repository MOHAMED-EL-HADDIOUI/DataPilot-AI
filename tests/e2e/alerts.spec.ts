import { test, expect } from '@playwright/test';
test.describe('Alerts', () => {
  test('create, evaluate, investigate', async ({ page }) => {
    // The alerts page surfaces evaluate results via native dialogs; capture them.
    let dialogMessage = '';
    page.on('dialog', async (dialog) => {
      dialogMessage = dialog.message();
      await dialog.accept();
    });
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/alerts');
    await expect(page.getByText('Alerts').first()).toBeVisible();
    await page.click('button:has-text("New Alert")');
    await page.fill('input[placeholder*="Revenue Drop"]', 'E2E Revenue Alert');
    // The dataset select auto-populates from an async fetch; wait for it so
    // Create doesn't bail with "Name and dataset required".
    await expect(page.locator('select').nth(0)).not.toHaveValue('');
    await page.locator('select').nth(1).selectOption('threshold');
    await page.click('button:has-text("Create")');
    await expect(page.locator('body')).toContainText(/E2E Revenue Alert|Revenue Alert/i, { timeout: 15000 });
    await page.locator('button:has-text("Evaluate")').first().click();
    await expect.poll(() => dialogMessage, { timeout: 20000 }).toMatch(/Triggered|Evidence|Not triggered/i);
    await page.locator('button:has-text("Investigate")').first().click();
    await expect(page.locator('body')).toContainText(/Investigation|Evidence/i, { timeout: 25000 });
  });
});
