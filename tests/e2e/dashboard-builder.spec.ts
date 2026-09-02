import { test, expect } from '@playwright/test';
test.describe('Dashboard Builder', () => {
  test('create, add widget, save layout', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/dashboard/builder');
    await expect(page.locator('body')).toContainText(/Builder|Dashboard/i);
    await page.click('button:has-text("New Dashboard")');
    await page.waitForTimeout(1000);
    await page.click('button:has-text("KPI")');
    await page.waitForTimeout(1000);
    await expect(page.locator('body')).toContainText(/KPI|Canvas/i);
    let dialogMessage = '';
    page.on('dialog', async d => { dialogMessage = d.message(); await d.accept(); });
    await page.click('button:has-text("Save Layout")');
    // Layout save is confirmed via a native dialog, not body text
    await expect.poll(() => dialogMessage, { timeout: 10000 }).toMatch(/saved/i);
  });
  test('NL dashboard generation', async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    await page.goto('/dashboard/builder');
    await page.fill('textarea', 'Build me an executive revenue dashboard');
    await page.click('button:has-text("Generate Dashboard")');
    await page.waitForTimeout(3000);
    await expect(page.locator('body')).toContainText(/Generated|Executive/i);
  });
});
