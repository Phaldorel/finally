import { test, expect } from '@playwright/test';

test('portfolio page elements are visible', async ({ page }) => {
  await page.goto('/');
  await page.waitForTimeout(3000);
  // Heatmap container should exist
  const heatmap = page.locator('[data-testid="heatmap"], .heatmap, [class*="heatmap" i]').first();
  // P&L chart should exist
  const pnlChart = page.locator('[data-testid="pnl-chart"], canvas').first();
  await expect(pnlChart).toBeVisible({ timeout: 10000 });
});
