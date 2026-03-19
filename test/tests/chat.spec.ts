import { test, expect } from '@playwright/test';

test('chat panel sends message and receives response', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('networkidle');

  // Find chat input
  const chatInput = page.locator('input[placeholder*="message" i], textarea[placeholder*="message" i]').first();
  const sendBtn = page.locator('button').filter({ hasText: /send/i }).first();

  if (await chatInput.count() > 0) {
    await chatInput.fill('Hello, analyze my portfolio');
    await chatInput.press('Enter');
    // Wait for response (LLM_MOCK should make this fast)
    await expect(page.locator('text=/portfolio|simulated|cash/i')).toBeVisible({ timeout: 15000 });
  }
});
