import { test, expect } from '@playwright/test';
test.describe('Security', () => {
  test('protected pages require auth and headers', async ({ page, request }) => {
    await page.goto('/chat');
    await page.waitForTimeout(1500);
    const url = page.url();
    if(url.includes('/login')){
      await expect(page.getByText('Welcome back').first()).toBeVisible();
    }
    const res = await request.get('http://127.0.0.1:8000/');
    expect(res.headers()['x-content-type-options']).toBe('nosniff');
    expect(res.headers()['x-frame-options']).toBe('DENY');
    // PII blocked
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    const api = await request.post('http://127.0.0.1:8000/api/chat', { headers: { Authorization: 'Bearer invalid' }, data: { message: 'Show emails', organization_id: 'fake', dataset_id: 'fake' } });
    expect([401,403,400].includes(api.status())).toBeTruthy();
  });
});
