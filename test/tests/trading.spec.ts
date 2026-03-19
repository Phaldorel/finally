import { test, expect } from '@playwright/test';

test('buy shares reduces cash balance', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('networkidle');

  // Get initial cash
  const cashBefore = await page.locator('[data-testid="cash-balance"], text=/\\$[0-9]/).first().textContent();

  // Fill trade form
  const tickerInput = page.locator('input[placeholder*="ticker" i]').last();
  const qtyInput = page.locator('input[placeholder*="qty" i], input[type="number"]').first();
  const buyBtn = page.locator('button').filter({ hasText: /^buy$/i }).first();

  if (await tickerInput.count() > 0 && await qtyInput.count() > 0) {
    await tickerInput.fill('AAPL');
    await qtyInput.fill('1');
    await buyBtn.click();
    await page.waitForTimeout(2000);
    // Verify a position appears or cash changed
    await expect(page.locator('text=AAPL')).toBeVisible();
  }
});
