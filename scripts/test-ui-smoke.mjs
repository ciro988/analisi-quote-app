// Controllo completo del sito in un browser vero (Chromium).
// Apre ogni pagina del menu su computer e su telefono e fallisce se una pagina:
//  - genera un errore JavaScript,
//  - resta vuota,
//  - resta bloccata su "Caricamento…" per più di 25 secondi,
//  - su telefono è più larga dello schermo (la pagina scivola di lato).
// Salva uno screenshot per pagina (telefono) in ./shots per il controllo visivo.
import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright";

const baseUrl = (process.env.WINPULSE_URL || "https://winpulse.pages.dev").replace(/\/$/, "");
const shotsDir = process.env.WINPULSE_SHOTS || "shots";
fs.mkdirSync(shotsDir, { recursive: true });
const browser = await chromium.launch({ headless: true });
const failures = [];
const visited = [];
let activePage = "initial";

async function openPage(page, id) {
  activePage = id;
  await page.evaluate(pid => {
    const item = document.querySelector(`#navigation .nav-item[data-page="${pid}"]`);
    const group = item?.closest("details"); if (group) group.open = true;
    item?.click();
  }, id);
  const started = Date.now();
  let text = "";
  while (Date.now() - started < 25000) {
    await page.waitForTimeout(500);
    text = (await page.locator("#content").innerText().catch(() => "")).trim();
    if (text && !/Caricamento|Calcolo le giocate|Verifico i risultati/i.test(text.slice(0, 600))) break;
  }
  return text;
}

try {
  // ---- Computer ----
  const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
  await page.addInitScript(() => { try { localStorage.setItem("winpulse-18", "1"); } catch {} });
  page.on("pageerror", error => failures.push({ page: activePage, error: "JS: " + error.message }));
  await page.goto(baseUrl + "/", { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForSelector("#navigation .nav-item[data-page]", { state: "attached", timeout: 30000 });
  const pageIds = await page.locator("#navigation .nav-item[data-page]").evaluateAll(items =>
    [...new Set(items.map(item => item.dataset.page).filter(Boolean))]);
  assert.ok(pageIds.length >= 30, `Menu troppo corto: ${pageIds.length} pagine`);
  for (const removed of ["auto", "fixturescout", "oddsmovement", "archive", "matchcenter"]) {
    assert.ok(!pageIds.includes(removed), `La pagina doppione ${removed} è ancora nel menu`);
  }
  for (const id of pageIds) {
    const text = await openPage(page, id);
    const crumb = (await page.locator("#crumb").innerText()).trim();
    if (!text) failures.push({ page: id, error: "pagina vuota" });
    else if (/Caricamento/i.test(text.slice(0, 600))) failures.push({ page: id, error: "bloccata su Caricamento" });
    if (!crumb) failures.push({ page: id, error: "titolo in alto vuoto" });
    visited.push({ id, chars: text.length });
  }

  // I vecchi indirizzi dei doppioni portano alla pagina che li sostituisce.
  for (const [oldId, newId] of [["auto", "smartslip"], ["fixturescout", "trends"], ["oddsmovement", "oddshistory"], ["archive", "ticketarchive"], ["matchcenter", "events"]]) {
    activePage = "alias-" + oldId;
    await page.goto(baseUrl + "/#" + oldId, { waitUntil: "domcontentloaded" }); await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2500);
    const view = await page.evaluate(() => document.body.dataset.view);
    if (view !== newId) failures.push({ page: activePage, error: `porta a ${view} invece di ${newId}` });
  }

  // ---- Telefono ----
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
  await mobile.addInitScript(() => { try { localStorage.setItem("winpulse-18", "1"); } catch {} });
  mobile.on("pageerror", error => failures.push({ page: activePage, error: "JS telefono: " + error.message }));
  await mobile.goto(baseUrl + "/", { waitUntil: "domcontentloaded", timeout: 60000 });
  await mobile.waitForSelector("#navigation .nav-item[data-page]", { state: "attached", timeout: 30000 });
  for (const id of pageIds) {
    const text = await openPage(mobile, id);
    activePage = "telefono-" + id;
    await mobile.evaluate(() => window.scrollTo(0, 0));
    const overflow = await mobile.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (overflow > 2) failures.push({ page: activePage, error: `la pagina è più larga dello schermo di ${overflow}px` });
    if (!text) failures.push({ page: activePage, error: "pagina vuota" });
    await mobile.screenshot({ path: `${shotsDir}/${String(pageIds.indexOf(id) + 1).padStart(2, "0")}-${id}.png` });
  }
  // Mister: il personaggio 3D deve comparire (o, senza 3D, la versione solo voce) senza errori.
  activePage = "mister";
  await mobile.evaluate(() => { window.scrollTo(0, 0); document.querySelector('.bottom-nav [data-page="home"]')?.click(); });
  let misterState = "assente";
  for (let i = 0; i < 60; i++) { misterState = await mobile.evaluate(() => { const s = document.getElementById("misterStage"); return !s ? "assente" : s.classList.contains("ready") ? "3d" : s.classList.contains("no3d") ? "solo-voce" : "caricamento"; }); if (misterState === "3d" || misterState === "solo-voce") break; await mobile.waitForTimeout(1000); }
  await mobile.waitForTimeout(2500);
  await mobile.screenshot({ path: `${shotsDir}/00-mister.png` });
  console.log("Mister dettagli:", JSON.stringify(await mobile.evaluate(() => { const c = document.querySelector("#misterAvatar canvas"), st = document.getElementById("misterStage"), r = st?.getBoundingClientRect(), h = window.__mister?.head; return { canvas: c ? [c.width, c.height, c.clientWidth, c.clientHeight] : null, stage: r ? [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] : null, armature: !!h?.armature, view: h?.viewName, children: h?.scene?.children?.length }; })));
  if (process.env.MISTER_BIG) { await mobile.evaluate(() => { const s = document.getElementById("misterStage"); s.style.width = "380px"; s.style.height = "640px"; s.style.bottom = "100px"; window.dispatchEvent(new Event("resize")); }); await mobile.waitForTimeout(2500); await mobile.screenshot({ path: `${shotsDir}/00-mister-big.png` }); }
  await mobile.evaluate(() => document.getElementById("misterTap")?.click());
  await mobile.waitForTimeout(800);
  await mobile.screenshot({ path: `${shotsDir}/00-mister-panel.png` });
  console.log("Mister:", misterState);
  if (misterState === "assente") failures.push({ page: "mister", error: "Mister non compare" });
  // Animazioni di Mister quando non è in uso (screenshot per il controllo visivo).
  for (const routine of ["caffe", "pisolino"]) {
    activePage = "mister-" + routine;
    await mobile.goto(baseUrl + "/?misteridle=" + routine, { waitUntil: "domcontentloaded" });
    for (let i = 0; i < 40; i++) { const ok = await mobile.evaluate(() => document.getElementById("misterStage")?.classList.contains("ready")); if (ok) break; await mobile.waitForTimeout(1000); }
    await mobile.waitForTimeout(6000);
    await mobile.evaluate(() => { const s = document.getElementById("misterStage"); if (s) { s.style.width = "360px"; s.style.height = "600px"; } window.dispatchEvent(new Event("resize")); });
    await mobile.waitForTimeout(2500);
    await mobile.screenshot({ path: `${shotsDir}/00-mister-${routine}.png` });
  }
  // Barra in basso: 5 sezioni.
  const bottom = await mobile.locator(".bottom-nav [data-section]").count();
  if (bottom !== 5) failures.push({ page: "barra-in-basso", error: `attese 5 sezioni, trovate ${bottom}` });

  console.log(JSON.stringify({ url: baseUrl, pagine: visited.length, visited }, null, 1));
  if (failures.length) {
    console.error("PROBLEMI TROVATI:\n" + failures.map(f => ` - ${f.page}: ${f.error}`).join("\n"));
    process.exitCode = 1;
  } else console.log("Tutte le pagine funzionano su computer e telefono.");
} finally {
  await browser.close();
}
