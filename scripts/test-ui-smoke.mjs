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
  assert.equal(pageIds.length, 41, `Expected 41 navigation pages, found ${pageIds.length}`);
  assert.ok(pageIds.includes("oddsoutliers"), "Odds Outliers must be available in navigation");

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

  activePage = "auto-date-selector";
  const autoItem = page.locator('#navigation .nav-item[data-page="auto"]').first();
  const autoGroup = autoItem.locator("xpath=ancestor::details[1]");
  if (await autoGroup.count()) await autoGroup.evaluate(element => { element.open = true; });
  await autoItem.click({ timeout: 10000 });
  await page.waitForSelector("#autoDateAll", { timeout: 15000 });
  const dateChecks = page.locator("[data-auto-date]");
  assert.equal(await dateChecks.count(), 7, "Generator must offer exactly seven calendar dates");
  assert.equal(await dateChecks.evaluateAll(items => items.filter(item => item.checked).length), 7, "All seven dates should be selected by default");
  await page.locator("#autoDateToday").evaluate(element => element.click());
  assert.equal(await dateChecks.evaluateAll(items => items.filter(item => item.checked).length), 1, "Oggi must select exactly one date");
  const todayValue = await dateChecks.evaluateAll(items => items.find(item => item.checked)?.dataset.autoDate);
  assert.equal(todayValue, await page.locator("[data-auto-date]").first().getAttribute("data-auto-date"), "Oggi must select the first date in the Rome calendar window");
  await page.locator("#autoDateTomorrow").evaluate(element => element.click());
  assert.equal(await dateChecks.evaluateAll(items => items.filter(item => item.checked).length), 1, "Domani must select exactly one date");
  const tomorrowValue = await dateChecks.evaluateAll(items => items.find(item => item.checked)?.dataset.autoDate);
  assert.notEqual(tomorrowValue, todayValue, "Domani must differ from Oggi");
  await page.locator("#autoDateAll").evaluate(element => element.click());
  assert.equal(await dateChecks.evaluateAll(items => items.filter(item => item.checked).length), 7, "Tutte must restore all seven dates");
  await dateChecks.nth(2).evaluate(input => { input.checked = false; input.dispatchEvent(new Event("change", { bubbles: true })); });
  assert.equal(await dateChecks.evaluateAll(items => items.filter(item => item.checked).length), 6, "Manual date selection must allow a custom multi-date range");
  visited.push({ id: "auto-date-selector", datesOffered: 7, today: todayValue, tomorrow: tomorrowValue, customSelectionCount: 6 });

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
