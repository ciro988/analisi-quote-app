// Audit del sito pubblicato (telefono, rete 4G simulata): tempi di ogni pagina, blocchi del browser,
// errori, chiamate fallite e segnali di dati mancanti. Scrive shots/audit.json e stampa una tabella.
import fs from "node:fs";
import { chromium } from "playwright";
const base = (process.env.WINPULSE_URL || "https://winpulse.pages.dev").replace(/\/$/, "");
fs.mkdirSync("shots", { recursive: true });
const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 393, height: 852 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36" });
const page = await ctx.newPage();
await page.addInitScript(() => { try { localStorage.setItem("winpulse-18", "1"); } catch {} });
const cdp = await ctx.newCDPSession(page);
await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 60, downloadThroughput: 1.6e6, uploadThroughput: 7.5e5 });
await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
let cur = "avvio"; const rows = {}; const R = id => rows[id] ||= { page: id, errors: [], failed: [], requests: 0, bytes: 0, longTasks: 0, longest: 0 };
page.on("pageerror", e => R(cur).errors.push(e.message.slice(0, 160)));
page.on("console", m => { if (m.type() === "error") R(cur).errors.push("console: " + m.text().slice(0, 160)); });
page.on("requestfailed", r => { if (!/google-analytics|favicon/.test(r.url())) R(cur).failed.push(r.url().replace(base, "").slice(0, 90) + " " + (r.failure()?.errorText || "")); });
page.on("response", async r => { const x = R(cur); x.requests++; if (r.status() >= 400) x.failed.push(r.status() + " " + r.url().replace(base, "").slice(0, 90)); const l = +(r.headers()["content-length"] || 0); x.bytes += l; });
await page.addInitScript(() => { window.__lt = []; try { new PerformanceObserver(l => { for (const e of l.getEntries()) window.__lt.push(e.duration); }).observe({ type: "longtask", buffered: true }); } catch {} });
const t0 = Date.now();
await page.goto(base + "/", { waitUntil: "domcontentloaded", timeout: 90000 });
await page.waitForSelector("#navigation .nav-item[data-page]", { state: "attached", timeout: 60000 });
const firstContent = Date.now() - t0;
let ready = 0; for (let i = 0; i < 120; i++) { const tx = (await page.locator("#content").innerText().catch(() => "")).slice(0, 800); if (tx && !/Caricamento|Calcolo le giocate/i.test(tx)) { ready = Date.now() - t0; break; } await page.waitForTimeout(500); }
R("avvio").ms = ready || null; R("avvio").firstContent = firstContent;
const ids = await page.locator("#navigation .nav-item[data-page]").evaluateAll(it => [...new Set(it.map(i => i.dataset.page).filter(Boolean))]);
const pull = async () => { const lt = await page.evaluate(() => { const a = window.__lt || []; window.__lt = []; return a; }); return lt; };
await pull();
for (const id of ids) {
  cur = id; const x = R(id); const s = Date.now();
  await page.evaluate(pid => { const it = document.querySelector(`#navigation .nav-item[data-page="${pid}"]`); const g = it?.closest("details"); if (g) g.open = true; it?.click(); }, id);
  let tx = "";
  while (Date.now() - s < 40000) { await page.waitForTimeout(300); tx = (await page.locator("#content").innerText().catch(() => "")).trim(); if (tx && !/Caricamento|Calcolo le giocate|Verifico i risultati|Carico |Leggo /i.test(tx.slice(0, 700))) break; }
  x.ms = Date.now() - s; x.stuck = /Caricamento|Calcolo|Verifico|Carico |Leggo /i.test(tx.slice(0, 700));
  await page.waitForTimeout(1200);
  const lt = await pull(); x.longTasks = lt.filter(d => d > 200).length; x.longest = Math.round(Math.max(0, ...lt));
  x.chars = tx.length; x.nd = (tx.match(/\bN\/D\b/g) || []).length;
  x.warn = (tx.match(/non disponibil|non riesco|errore|nessun[ao]? (dato|partita|risultat)|non trovat|impossibile/gi) || []).length;
  x.sample = (tx.match(/[^\n]*(non disponibil|non riesco|errore|non trovat|impossibile)[^\n]*/i) || [""])[0].slice(0, 160);
  await page.screenshot({ path: "shots/audit-" + id + ".png" }).catch(() => {});
}
// Tempi delle funzioni del server
const api = {};
for (const p of ["/api/live-scores", "/api/daily-doubles", "/api/odds", "/api/predictions", "/api/match-results", "/api/push?latest=1", "/data/teams/index.json", "/data/model-params.json"]) {
  const s = Date.now(); try { const r = await page.evaluate(async u => { const r = await fetch(u, { cache: "no-store" }); const t = await r.text(); return [r.status, t.length]; }, p); api[p] = { ms: Date.now() - s, status: r[0], size: r[1] }; } catch (e) { api[p] = { error: e.message }; }
}
await browser.close();
const list = Object.values(rows);
fs.writeFileSync("shots/audit.json", JSON.stringify({ base, list, api }, null, 1));
console.log("PAGINA".padEnd(16), "TEMPO", "BLOCCHI>200ms", "PIU_LUNGO", "ERRORI", "FALLITE", "N/D", "AVVISI");
for (const x of list) console.log(String(x.page).padEnd(16), String(x.ms ?? "-").padStart(6), String(x.longTasks).padStart(6), String(x.longest).padStart(8), String(x.errors.length).padStart(6), String(x.failed.length).padStart(6), String(x.nd ?? 0).padStart(4), String(x.warn ?? 0).padStart(4), x.stuck ? "BLOCCATA" : "", x.sample || "");
console.log("\nDETTAGLI ERRORI");
for (const x of list) if (x.errors.length || x.failed.length) console.log(x.page, "|", [...new Set(x.errors)].slice(0, 3).join(" ; "), "|", [...new Set(x.failed)].slice(0, 4).join(" ; "));
console.log("\nAPI"); for (const [k, v] of Object.entries(api)) console.log(k.padEnd(28), JSON.stringify(v));
console.log("\nAvvio: primo contenuto", rows.avvio.firstContent, "ms, pronto", rows.avvio.ms, "ms");
