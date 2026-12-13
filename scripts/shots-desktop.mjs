// Screenshot del sito su schermi da computer e tablet, con il menu nei vari stati.
import fs from "node:fs";
import { chromium } from "playwright";
const base = (process.env.WINPULSE_URL || "https://winpulse.pages.dev").replace(/\/$/, "");
fs.mkdirSync("shots", { recursive: true });
const browser = await chromium.launch({ headless: true });
for (const [name, w, h] of [["d1366", 1366, 768], ["d1920", 1920, 1080], ["t1024", 1024, 768], ["d1280", 1280, 720]]) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.addInitScript(() => { try { localStorage.setItem("winpulse-18", "1"); } catch {} });
  await page.goto(base + "/", { waitUntil: "domcontentloaded", timeout: 90000 });
  await page.waitForSelector("#navigation .nav-item[data-page]", { state: "attached", timeout: 60000 });
  await page.waitForTimeout(3500);
  await page.screenshot({ path: `shots/web-${name}-home.png` });
  // misure del menu
  const info = await page.evaluate(() => {
    const q = s => document.querySelector(s), r = el => el ? (({ x, y, width, height }) => ({ x: Math.round(x), y: Math.round(y), w: Math.round(width), h: Math.round(height) }))(el.getBoundingClientRect()) : null;
    const nav = q("#navigation"), tabs = q("#sectionTabs");
    const vis = el => { if (!el) return false; const s = getComputedStyle(el); return s.display !== "none" && s.visibility !== "hidden" && el.getBoundingClientRect().width > 0; };
    return { nav: r(nav), navVisible: vis(nav), navDisplay: nav && getComputedStyle(nav).display, navPos: nav && getComputedStyle(nav).position, tabs: r(tabs), tabsVisible: vis(tabs), tabsOverflow: tabs ? tabs.scrollWidth - tabs.clientWidth : null, items: [...document.querySelectorAll("#navigation .nav-item")].filter(vis).length, menuBtn: vis(q("#menuToggle, .menu-toggle, [data-menu-toggle]")), bottom: r(q(".bottom-nav, #bottomNav")), bottomVisible: vis(q(".bottom-nav, #bottomNav")), bodyOverflowX: document.documentElement.scrollWidth - innerWidth };
  });
  console.log(name, JSON.stringify(info));
  // apre il menu (se c'è il pulsante) e fotografa
  const btn = page.locator("#menuToggle, .menu-toggle, [data-menu-toggle], button[aria-label*='enu']").first();
  if (await btn.isVisible().catch(() => false)) { await btn.click().catch(() => {}); await page.waitForTimeout(800); await page.screenshot({ path: `shots/web-${name}-menu.png` }); await page.keyboard.press("Escape").catch(() => {}); }
  // una pagina interna
  await page.evaluate(() => document.querySelector('#navigation .nav-item[data-page="smartslip"]')?.click());
  await page.waitForTimeout(2500); await page.screenshot({ path: `shots/web-${name}-smartslip.png` });
  await page.close();
}
await browser.close();
