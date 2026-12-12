// Carica il vero motore di WINPULSE (site/app.js) in un browser simulato (jsdom),
// così i bot usano esattamente gli stessi calcoli del sito: modello, mercati, quote, esiti.
// I dati vengono letti dal sito pubblicato (winpulse.pages.dev) e dalle fonti pubbliche.
import { JSDOM } from "jsdom";
import fs from "node:fs";
import vm from "node:vm";

export const SITE_URL = (process.env.WINPULSE_URL || "https://winpulse.pages.dev").replace(/\/$/, "");

export async function loadEngine({ siteDir = "site", waitMs = 5000 } = {}) {
  const html = fs.readFileSync(siteDir + "/index.html", "utf8");
  const dom = new JSDOM(html, { url: SITE_URL + "/", runScripts: "outside-only", pretendToBeVisual: true });
  const w = dom.window;
  const realFetch = globalThis.fetch;
  w.fetch = async (input, opts = {}) => {
    const url = new URL(String(input), SITE_URL + "/");
    // Prova locale: i file del sito si leggono dalla cartella invece che da internet.
    if (process.env.WINPULSE_LOCAL && url.origin === new URL(SITE_URL).origin && !url.pathname.startsWith("/api/")) {
      const f = siteDir + decodeURIComponent(url.pathname);
      const ok = fs.existsSync(f) && fs.statSync(f).isFile(), text = ok ? fs.readFileSync(f, "utf8") : "{}";
      return { ok, status: ok ? 200 : 404, headers: new Map(), json: async () => JSON.parse(text), text: async () => text, clone() { return this; } };
    }
    const res = await realFetch(url.href, { method: opts.method || "GET", headers: opts.headers, body: opts.body, signal: AbortSignal.timeout(45000) });
    const text = await res.text();
    return { ok: res.ok, status: res.status, headers: res.headers, json: async () => JSON.parse(text), text: async () => text, clone() { return this; } };
  };
  w.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {} });
  w.scrollTo = () => {};
  w.HTMLElement.prototype.scrollIntoView = () => {};
  w.Worker = class {
    constructor(u) {
      const me = this;
      const self = { postMessage: m => setTimeout(() => me.onmessage && me.onmessage({ data: m }), 0) };
      const ctx = vm.createContext({ self, fetch: (...a) => w.fetch(...a), console, setTimeout, clearTimeout, Intl, Date, Math, JSON, URL, Promise, AbortController, AbortSignal, TextDecoder });
      ctx.globalThis = ctx;
      vm.runInContext(fs.readFileSync(siteDir + "/" + String(u).replace(/^\.\//, "").split("?")[0], "utf8"), ctx);
      this.self = self;
    }
    postMessage(m) { setTimeout(() => this.self.onmessage && this.self.onmessage({ data: m }), 0); }
    terminate() {}
    addEventListener() {}
  };
  w.console.error = () => {};
  // Le costanti (const) del sito restano chiuse nello script: le esportiamo qui.
  w.eval(fs.readFileSync(siteDir + "/app.js", "utf8") + ";globalThis.__state=state;globalThis.__C={SMART_TOP_COMPS,TODAY_GROUPS,PITCH_COMP_ALIAS,COMPS};");
  w.document.dispatchEvent(new w.Event("DOMContentLoaded"));
  w.dispatchEvent(new w.Event("load"));
  await new Promise(r => setTimeout(r, waitMs));
  const fn = name => w.eval(name);
  return { w, state: w.__state, fn, C: w.__C };
}

// Piccolo client per le funzioni del sito riservate alle automazioni.
export function api(token) {
  const call = async (path, opts = {}) => {
    const res = await fetch(SITE_URL + path, { ...opts, headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}), ...(opts.headers || {}) }, signal: AbortSignal.timeout(45000) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw Error(path + " -> HTTP " + res.status + " " + (body.error || ""));
    return body;
  };
  return {
    getBot: () => call("/api/bot"),
    saveState: s => call("/api/bot", { method: "PUT", body: JSON.stringify({ state: s }) }),
    notify: (title, body, url = "/") => call("/api/push", { method: "POST", body: JSON.stringify({ title, body, url }) }),
    dailyDoubles: () => call("/api/daily-doubles")
  };
}
