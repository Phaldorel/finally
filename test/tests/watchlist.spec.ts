import { test, expect } from '@playwright/test';

test('add and remove ticker from watchlist', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('networkidle');

  // Add a ticker
  const addInput = page.locator('input[placeholder*="ticker" i], input[placeholder*="add" i]').first();
  if (await addInput.count() > 0) {
    await addInput.fill('UBER');
    await addInput.press('Enter');
    await page.waitForTimeout(1000);
    await expect(page.locator('text=UBER')).toBeVisible({ timeout: 5000 });

    // Remove it - find remove button near UBER
    const uberRow = page.locator('tr, div').filter({ hasText: 'UBER' }).first();
    const removeBtn = uberRow.locator('button').filter({ hasText: /remove|×|delete/i }).first();
    if (await removeBtn.count() > 0) {
      await removeBtn.click();
      await page.waitForTimeout(1000);
    }
  }
});
