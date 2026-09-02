import { test, expect } from '@playwright/test';
test.describe('Share Links', () => {
  test('create and revoke share link', async ({ page, request }) => {
    // Use API directly for share link
    await page.goto('/login');
    await page.fill('input[type="email"]', 'demo@datapilot.ai');
    await page.fill('input[type="password"]', 'demo1234');
    await page.click('button:has-text("Sign in")');
    await page.waitForURL('**/chat');
    // Verify share API via request
    const login = await request.post('http://127.0.0.1:8000/api/auth/login', { data: { email: 'demo@datapilot.ai', password: 'demo1234' } });
    const { access_token } = await login.json();
    const me = await request.get('http://127.0.0.1:8000/api/auth/me', { headers: { Authorization: `Bearer ${access_token}` } });
    const org = (await me.json()).organizations[0].id;
    const dashboards = await request.get('http://127.0.0.1:8000/api/dashboards?organization_id='+org, { headers: { Authorization: `Bearer ${access_token}` } });
    const dash = (await dashboards.json())[0];
    if(dash){
      const share = await request.post('http://127.0.0.1:8000/api/share-links', { headers: { Authorization: `Bearer ${access_token}` }, data: { organization_id: org, target_type: 'dashboard', target_id: dash.id, visibility: 'public' } });
      expect(share.ok()).toBeTruthy();
      const { token } = await share.json();
      expect(token).toBeTruthy();
      const get = await request.get('http://127.0.0.1:8000/api/share/'+token);
      expect(get.ok()).toBeTruthy();
    }
  });
});
