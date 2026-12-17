// WINPULSE · quote di riserva da OddsPapi (segreto GitHub ODDSPAPI_API_KEY).
// Piano gratuito: 250 richieste al mese. Una volta al giorno: 1 richiesta calendario + fino a 6 partite
// (≈ 210 al mese). Le partite scelte sono quelle dei campionati principali che iniziano entro 36 ore e che
// NON hanno già quote nel file ODSS. Salva site/data/odds-backup-oddspapi.json (stesso formato delle altre riserve).
// Campionati e mercati (che cambiano raramente) sono salvati in site/data/oddspapi-meta.json e riletti ogni 14 giorni.
import { readFileSync, writeFileSync } from "node:fs";

const key = process.env.ODDSPAPI_API_KEY;
const OUT = "site/data/odds-backup-oddspapi.json";
const META = "site/data/oddspapi-meta.json";
const API = "https://api.oddspapi.io/v4";
// Numero di partite al giorno: di più quando le quote ODSS sono ferme (file più vecchio di 12 ore), di meno
// quando ODSS funziona. Un contatore tiene il conto delle 250 richieste nei 30 giorni.
const BUDGET = Number(process.env.ODDSPAPI_BUDGET || 240);
let MAX_FIXTURES = 3;
if (!key) { console.log("ODDSPAPI_API_KEY assente: quote OddsPapi non aggiornate."); process.exit(0); }

// Campionati da coprire: [nome WINPULSE, nome torneo OddsPapi, categoria/paese]
const TARGETS = [
  ["Serie A", "Serie A", "Italy"], ["Premier League", "Premier League", "England"], ["La Liga", "LaLiga", "Spain"],
  ["Bundesliga", "Bundesliga", "Germany"], ["Ligue 1", "Ligue 1", "France"], ["Champions League", "UEFA Champions League", "International Clubs"],
  ["Europa League", "UEFA Europa League", "International Clubs"], ["Conference League", "UEFA Conference League", "International Clubs"],
  ["Serie B", "Serie B", "Italy"], ["Eredivisie", "Eredivisie", "Netherlands"], ["Liga Portugal", "Liga Portugal", "Portugal"]
];
let used = 0;
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function get(path, params = {}) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const q = new URLSearchParams({ ...params, apiKey: key });
    const r = await fetch(API + path + "?" + q); used++;
    if (r.status === 429) { const b = await r.json().catch(() => ({})); const wait = Math.min(15000, Number(b?.error?.retryMs) || 5000); await sleep(wait); continue; }
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(path + " HTTP " + r.status + " " + (await r.text()).slice(0, 160));
    return r.json();
  }
  throw new Error(path + ": troppe richieste ravvicinate");
}
const norm = s => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");
const sameTeam = (x, y) => !!x && !!y && (x === y || (x.length > 4 && y.length > 4 && (x.includes(y) || y.includes(x))));

// 1. Campionati e mercati (salvati, riletti ogni 14 giorni)
let meta = null;
try { meta = JSON.parse(readFileSync(META, "utf8")); } catch {}
if (!meta || Date.now() - Date.parse(meta.savedAt || 0) > 14 * 864e5) {
  const tournaments = await get("/tournaments", { sportId: 10 }) || [];
  const markets = await get("/markets", { sportId: 10 }) || [];
  const list = Array.isArray(tournaments) ? tournaments : tournaments.data || [];
  const mk = Array.isArray(markets) ? markets : markets.data || [];
  const tmap = {};
  for (const [name, tname, cat] of TARGETS) {
    const t = list.find(x => norm(x.tournamentName) === norm(tname) && norm(x.categoryName) === norm(cat))
      || list.find(x => norm(x.tournamentName).includes(norm(tname)) && norm(x.categoryName) === norm(cat));
    if (t) tmap[t.tournamentId] = name;
  }
  meta = { savedAt: new Date().toISOString(), tournaments: tmap,
    markets: mk.map(m => ({ marketId: String(m.marketId), name: m.marketName, handicap: m.handicap, period: m.period, outcomes: m.outcomes || null })) };
  writeFileSync(META, JSON.stringify(meta));
  console.log("Campionati trovati:", Object.values(tmap).join(", "), "| mercati:", meta.markets.length);
  console.log("Esempi mercati:", JSON.stringify(meta.markets.filter(m => /over|under|total|both|double/i.test(m.name || "")).slice(0, 12)));
}
// Mercati riconosciuti: 1X2 (101), Over/Under e Goal/No Goal del tempo regolamentare.
const marketDef = {};
for (const m of meta.markets) {
  const n = String(m.name || "").toLowerCase(), full = !m.period || /full|regular|match/i.test(String(m.period));
  if (!full) continue;
  const names = Array.isArray(m.outcomes) ? Object.fromEntries(m.outcomes.map(o => [String(o.outcomeId ?? o.id), o.outcomeName ?? o.name ?? ""])) : null;
  if (m.marketId === "101") marketDef[m.marketId] = { type: "1x2" };
  else if (/^(total|over ?\/? ?under|totals)/.test(n) && !/team|corner|card|asian|home|away/.test(n) && Number.isFinite(Number(m.handicap))) marketDef[m.marketId] = { type: "ou", line: Number(m.handicap), names };
  else if (/both teams to score/.test(n) && !/half|and|&/.test(n)) marketDef[m.marketId] = { type: "btts", names };
}

// Contatore delle richieste nel periodo di 30 giorni
const now = Date.now();
if (!meta.usage || now - Date.parse(meta.usage.start) > 30 * 864e5) meta.usage = { start: new Date().toISOString(), used: 0 };
meta.usage.used += used; // richieste per campionati/mercati appena fatte
const daysLeft = Math.max(1, 30 - Math.floor((now - Date.parse(meta.usage.start)) / 864e5));
const remaining = BUDGET - meta.usage.used;
let odssStale = true;
try { odssStale = now - Date.parse(JSON.parse(readFileSync("site/data/odds-feed.json", "utf8")).generatedAt) > 12 * 3600e3; } catch {}
const reserveLater = 4 * (daysLeft - 1); // tiene 3 partite + calendario al giorno per i giorni che restano
MAX_FIXTURES = odssStale ? Math.max(0, Math.min(14, remaining - reserveLater - 1)) : Math.max(0, Math.min(3, Math.floor(remaining / daysLeft) - 1));
if (process.env.ODDSPAPI_MAX_FIXTURES) MAX_FIXTURES = Number(process.env.ODDSPAPI_MAX_FIXTURES);
console.log("ODSS fermo:", odssStale, "| richieste usate nel periodo:", meta.usage.used, "/", BUDGET, "| giorni rimasti:", daysLeft, "| partite oggi:", MAX_FIXTURES);
const usedBefore = used;

// 2. Calendario dei prossimi giorni (1 richiesta)
const from = new Date().toISOString().slice(0, 10), to = new Date(Date.now() + 2 * 864e5).toISOString().slice(0, 10);
const fx = await get("/fixtures", { sportId: 10, from, to }) || [];
const fixtures = (Array.isArray(fx) ? fx : fx.data || []).filter(f => meta.tournaments[f.tournamentId] && f.hasOdds !== false);
let covered = [];
try { covered = JSON.parse(readFileSync("site/data/odds-feed.json", "utf8")).odds.map(r => [norm(r.home_team), norm(r.away_team)]); } catch {}
const soon = Date.now() + 36 * 3600e3;
const order = Object.fromEntries(TARGETS.map(([n], i) => [n, i]));
const pick = fixtures
  .filter(f => { const t = Date.parse(f.startTime); return t > Date.now() && t < soon; })
  .filter(f => !covered.some(([h, a]) => sameTeam(h, norm(f.participant1Name)) && sameTeam(a, norm(f.participant2Name))))
  .sort((a, b) => order[meta.tournaments[a.tournamentId]] - order[meta.tournaments[b.tournamentId]] || Date.parse(a.startTime) - Date.parse(b.startTime))
  .slice(0, MAX_FIXTURES);

// 3. Quote delle partite scelte (1 richiesta per partita)
const rows = [];
const report = {};
for (const f of pick) {
  await sleep(1500);
  let data;
  try { data = await get("/odds", { fixtureId: f.fixtureId }); } catch (e) { console.log("Quote non lette:", f.participant1Name, "-", f.participant2Name, e.message); continue; }
  const books = data?.bookmakerOdds || {};
  const byMarket = new Map();
  for (const [slug, b] of Object.entries(books)) {
    if (b.suspended || b.bookmakerIsActive === false) continue;
    for (const [mid, m] of Object.entries(b.markets || {})) {
      const def = marketDef[mid]; if (!def) continue;
      const ids = Object.keys(m.outcomes || {}).sort((x, y) => Number(x) - Number(y));
      const price = id => { const p = m.outcomes[id]?.players?.["0"]; return p && p.active !== false && Number(p.price) > 1 ? Number(p.price) : null; };
      let outcomes = null;
      if (def.type === "1x2" && ids.length >= 3) outcomes = { HOME: price(ids[0]), DRAW: price(ids[1]), AWAY: price(ids[2]) };
      else if ((def.type === "ou" || def.type === "btts") && ids.length === 2) {
        // Se il catalogo mercati dà i nomi degli esiti li usiamo; altrimenti ordine per ID (Over/Sì prima).
        const names = def.names || {};
        const isFirst = id => /over|yes|^s[iì]/i.test(names[id] || "");
        const [a, b] = names[ids[0]] || names[ids[1]] ? (isFirst(ids[0]) ? [ids[0], ids[1]] : [ids[1], ids[0]]) : [ids[0], ids[1]];
        outcomes = def.type === "ou" ? { OVER: price(a), UNDER: price(b) } : { YES: price(a), NO: price(b) };
      }
      if (!outcomes || Object.values(outcomes).some(v => !v)) continue;
      const k = def.type + "|" + (def.line ?? "");
      if (!byMarket.has(k)) byMarket.set(k, { def, books: [] });
      byMarket.get(k).books.push({ key: slug, name: slug, outcomes });
    }
  }
  const league = meta.tournaments[f.tournamentId];
  for (const { def, books: list } of byMarket.values())
    rows.push({ event: f.participant1Name + " - " + f.participant2Name, league, home_team: f.participant1Name, away_team: f.participant2Name,
      commence_time: f.startTime, source: "OddsPapi", market: def.type, ...(def.line != null ? { line: def.line } : {}), bookmakers: list });
  report[f.participant1Name + " - " + f.participant2Name] = byMarket.size + " mercati, " + Object.keys(books).length + " bookmaker";
}
meta.usage.used += used - usedBefore;
writeFileSync(META, JSON.stringify(meta));
writeFileSync(OUT, JSON.stringify({ source: "OddsPapi", generatedAt: new Date().toISOString(), requests: used, odds: rows }));
console.log(JSON.stringify({ requests: used, fixturesInTargets: fixtures.length, picked: pick.length, rows: rows.length, report }, null, 2));
