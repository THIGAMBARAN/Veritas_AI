import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

async function audit(page: import('@playwright/test').Page) {
  const result = await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze();
  expect(result.violations, JSON.stringify(result.violations, null, 2)).toEqual([]);
}

test('Initial view meets automated WCAG A/AA checks and keyboard skip works', async ({page}) => {
  await page.goto('/');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', {name: 'Skip to main content'})).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#main')).toBeFocused();
  await audit(page);
});

test('Backend-integrated results and prompt injection remain accessible', async ({page}) => {
  await page.goto('/');
  await page.getByRole('button', {name:'Run research'}).click();
  await expect(page.getByRole('heading', {name:'Research results'})).toBeVisible();
  const baseline = await page.locator('.metric dd').nth(0).textContent();
  await page.getByRole('button', {name:'Poisoned text'}).click();
  await page.getByRole('button', {name:'Run research'}).click();
  await expect(page.getByRole('heading', {name:'TrustShield verdict: blocked'})).toBeVisible();
  await expect(page.locator('.metric dd').nth(1)).toHaveText(baseline!);
  await audit(page);
});

test('Mobile layout and shock slider', async ({page}) => {
  await page.setViewportSize({width:320,height:800});
  await page.goto('/');
  await page.getByRole('button', {name:'Hypothetical rate hike'}).click();
  await expect(page.getByRole('slider')).toBeVisible();
  await page.getByRole('slider').fill('100');
  await page.getByRole('button', {name:'Run research'}).click();
  await expect(page.getByRole('heading', {name:'TrustShield verdict: scenario'})).toBeVisible();
  const widths = await page.evaluate(() => ({scroll:document.documentElement.scrollWidth, width:innerWidth}));
  expect(widths.scroll).toBeLessThanOrEqual(widths.width);
  await audit(page);
});
