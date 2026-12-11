import assert from "node:assert/strict";
import { chromium } from "playwright";

const baseUrl = process.env.WINPULSE_URL || "https://winpulse.pages.dev";
const browser = await chromium.launch({ headless: true });
const failures = [];
const visited = [];
let activePage = "initial";

try {
  const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
  page.on("pageerror", error => failures.push({ page: activePage, error: error.message }));
  await page.goto(baseUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForSelector("#navigation .nav-item[data-page]", { timeout: 30000 });
  await page.waitForSelector("#content", { timeout: 10000 });

  const pageIds = await page.locator("#navigation .nav-item[data-page]").evaluateAll(items =>
    [...new Set(items.map(item => item.dataset.page).filter(Boolean))]
  );
  assert.equal(pageIds.length, 40, `Expected 40 navigation pages, found ${pageIds.length}`);

  for (const id of pageIds) {
    activePage = id;
    const item = page.locator(`#navigation .nav-item[data-page="${id}"]`).first();
    const group = item.locator("xpath=ancestor::details[1]");
    if (await group.count()) await group.evaluate(element => { element.open = true; });
    await item.click({ timeout: 10000 });
    await page.waitForTimeout(350);
    const crumb = (await page.locator("#crumb").innerText()).trim();
    const content = (await page.locator("#content").innerText()).trim();
    if (!crumb) failures.push({ page: id, error: "breadcrumb is empty" });
    if (!content) failures.push({ page: id, error: "content area is empty" });
    visited.push({ id, crumb, contentLength: content.length });
  }

  activePage = "mobile-menu";
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  mobile.on("pageerror", error => failures.push({ page: activePage, error: error.message }));
  await mobile.goto(baseUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
  await mobile.waitForSelector("#mobileMenu", { timeout: 15000 });
  for (const id of ["home", "matchcenter", "predictions", "dailydoubles", "datacontrol"]) {
    activePage = "mobile-" + id;
    await mobile.locator("#mobileMenu").click();
    const item = mobile.locator(`#navigation .nav-item[data-page="${id}"]`).first();
    const group = item.locator("xpath=ancestor::details[1]");
    if (await group.count()) await group.evaluate(element => { element.open = true; });
    await item.click({ timeout: 10000 });
    await mobile.waitForTimeout(350);
    const content = (await mobile.locator("#content").innerText()).trim();
    if (!content) failures.push({ page: activePage, error: "mobile content area is empty" });
  }

  console.log(JSON.stringify({
    url: baseUrl,
    desktopPagesVisited: visited.length,
    mobilePagesVisited: 5,
    pageErrors: failures,
    pages: visited
  }, null, 2));
  assert.equal(failures.length, 0, "UI smoke test found empty pages or uncaught JavaScript errors");
} finally {
  await browser.close();
}
