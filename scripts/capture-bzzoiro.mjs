// WINPULSE · quote medie (consenso) da Bzzoiro Sports Data (segreto GitHub BZZOIRO_API_KEY).
// Piano calcio gratuito: una quota "di consenso" per mercato (media dei bookmaker). Licenza: si possono
// mostrare nel proprio sito; vietato ridistribuire i dati grezzi come archivio o feed. Nessuna attribuzione richiesta.
// Salva site/data/odds-backup-bzzoiro.json nello stesso formato delle altre riserve: 1X2, doppia chance,
// Over/Under 0.5–3.5 e Goal/No Goal delle partite dei prossimi 3 giorni.
import { writeFileSync, readFileSync } from "node:fs";

const key = process.env.BZZOIRO_API_KEY;
const OUT = "site/data/odds-backup-bzzoiro.json";
const API = "https://sports.bzzoiro.com/api/v2";
const MAX_PAGES = Number(process.env.BZZOIRO_MAX_PAGES || 60);
if (!key) { console.log("BZZOIRO_API_KEY assente: quote Bzzoiro non aggiornate."); process.exit(0); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
let requests = 0;
let limitHeaders = null; // intestazioni sul limite giornaliero del piano gratuito (per sapere quanto margine c'è)
async function getAll(path, params, label) {
  const out = [];
  let url = API + path + "?" + new URLSearchParams({ limit: "200", ...params });
  for (let page = 0; url && page < MAX_PAGES; page++) {
    let r;
    for (let attempt = 0; attempt < 4; attempt++) {
      r = await fetch(url, { headers: { authorization: "Token " + key, accept: "application/json", "user-agent": "winpulse" } }); requests++;
      if (r.status !== 429) break;
      await sleep(Math.min(30000, (Number(r.headers.get("retry-after")) || 5) * 1000));
    }
    const lh = {}; r.headers.forEach((v, k) => { if (/limit|remaining|quota|allowance|reset/i.test(k)) lh[k] = v; });
    if (Object.keys(lh).length) limitHeaders = lh;
    if (!r.ok) { console.log(label + ": HTTP " + r.status + " " + (await r.text()).slice(0, 200)); break; }
    const data = await r.json();
    const rows = Array.isArray(data) ? data : data.results || [];
    out.push(...rows);
    url = Array.isArray(data) ? null : data.next || null;
    await sleep(400);
  }
  return out;
}

const now = new Date(), to = new Date(Date.now() + 3 * 864e5);
const day = d => d.toISOString().slice(0, 10);
// 1. Partite in arrivo (l'oggetto evento è descritto nelle previsioni: id, event_date, home_team, away_team, league_name)
let events = await getAll("/events/", { date_from: day(now), date_to: day(to), status: "upcoming" }, "events");
if (!events.length) {
  const preds = await getAll("/predictions/", { status: "upcoming", date_from: day(now), date_to: day(to) }, "predictions");
  events = preds.map(p => p.event).filter(Boolean);
}
const byId = new Map();
for (const e of events) {
  const t = Date.parse(e.event_date || e.start_time || e.date);
  if (!e.id || !(t > Date.now() - 3600e3) || t > to.getTime()) continue;
  const name = x => typeof x === "object" && x ? x.name : x;
  byId.set(e.id, { home: name(e.home_team), away: name(e.away_team), league: e.league_name || name(e.league) || "", time: new Date(t).toISOString() });
}
console.log("Partite in arrivo:", byId.size, "(eventi letti:", events.length + ")");
if (events[0]) console.log("Esempio evento:", JSON.stringify(events[0]).slice(0, 400));

// 1b. Previsioni del modello Bzzoiro ("seconda opinione"): 1X2, Over 1.5/2.5/3.5, Goal, gol attesi, risultato più probabile
const preds = await getAll("/predictions/", { date_from: day(now), date_to: day(to) }, "predictions");
const predictions = preds.filter(p => p.event && Date.parse(p.event.event_date) > Date.now() - 3600e3).map(p => {
  const m = p.markets || {}, r = m.match_result || {}, ou = m.over_under || {};
  return { home: p.event.home_team, away: p.event.away_team, league: p.event.league_name, time: p.event.event_date,
    p1: r.prob_home, px: r.prob_draw, p2: r.prob_away, o15: ou.prob_over_15, o25: ou.prob_over_25, o35: ou.prob_over_35,
    btts: m.btts?.prob_yes, xgH: m.expected_goals?.home, xgA: m.expected_goals?.away, score: m.score?.most_likely,
    conf: p.model?.confidence, version: p.model?.version, updated: p.updated_at };
});
writeFileSync("site/data/predictions-bzzoiro.json", JSON.stringify({ source: "Bzzoiro Sports Data", generatedAt: new Date().toISOString(), predictions }));
console.log("Previsioni Bzzoiro:", predictions.length);

// 2. Quote di consenso pre-partita aggiornate negli ultimi 2 giorni
const odds = await getAll("/odds/", { bookmaker_slug: "consensus", is_live: "false", updated_after: new Date(Date.now() - 2 * 864e5).toISOString() }, "odds");
if (odds[0]) console.log("Esempio quota:", JSON.stringify(odds[0]).slice(0, 400));
// 2b. Partite rimaste senza quote: richiesta per singola partita (al massimo BZZOIRO_MAX_EVENTS per giro)
// Giro completo (partite una per una) solo al mattino; a pranzo solo l'aggiornamento veloce.
const morning = new Date().getUTCHours() < 9;
const MAX_EVENTS = Number(process.env.BZZOIRO_MAX_EVENTS || (morning ? 400 : 0));
const haveOdds = new Set(odds.map(o => o.event_id));
const missing = [...byId.keys()].filter(id => !haveOdds.has(id)).sort((a, b) => Date.parse(byId.get(a).time) - Date.parse(byId.get(b).time)).slice(0, MAX_EVENTS);
for (const id of missing) {
  const rows = await getAll("/odds/", { event_id: String(id), bookmaker_slug: "consensus", is_live: "false" }, "odds " + id);
  odds.push(...rows);
}
console.log("Partite completate una per una:", missing.length);
const OU = { over_under_05: 0.5, over_under_15: 1.5, over_under_25: 2.5, over_under_35: 3.5, over_under_45: 4.5 };
const OUTCOME = { HOME: "HOME", DRAW: "DRAW", AWAY: "AWAY", over: "OVER", under: "UNDER", yes: "YES", no: "NO", "1X": "1X", "12": "12", X2: "X2" };
const grouped = new Map();
for (const o of odds) {
  const ev = byId.get(o.event_id); if (!ev) continue;
  const market = o.market === "1x2" ? "1x2" : o.market in OU ? "ou" : o.market === "btts" ? "btts" : o.market === "double_chance" ? "dc"
    : o.market === "draw_no_bet" ? "dnb" : o.market === "total_corners" && Number.isFinite(Number(o.line)) && Math.abs(Number(o.line) % 1 - 0.5) < 0.01 ? "corners_ou" : null;
  if (!market || !(Number(o.decimal_odds) > 1) || !OUTCOME[o.outcome]) continue;
  const line = market === "corners_ou" ? Number(o.line) : OU[o.market];
  const k = o.event_id + "|" + o.market + "|" + (line ?? "");
  if (!grouped.has(k)) grouped.set(k, { ev, market, line, outcomes: {}, books: o.bookmaker_count || null, updated: o.updated_at || null });
  grouped.get(k).outcomes[OUTCOME[o.outcome]] = Number(o.decimal_odds);
}
const rows = [];
for (const g of grouped.values()) {
  const need = { "1x2": ["HOME", "DRAW", "AWAY"], ou: ["OVER", "UNDER"], corners_ou: ["OVER", "UNDER"], btts: ["YES", "NO"], dc: ["1X", "X2", "12"], dnb: ["HOME", "AWAY"] }[g.market];
  if (!need.every(x => g.outcomes[x])) continue;
  rows.push({ event: g.ev.home + " - " + g.ev.away, league: g.ev.league, home_team: g.ev.home, away_team: g.ev.away, commence_time: g.ev.time,
    source: "Bzzoiro (media)", market: g.market, ...(g.line != null ? { line: g.line } : {}),
    bookmakers: [{ key: "consensus", name: "Media mercato" + (g.books ? " (" + g.books + " bookmaker)" : ""), outcomes: g.outcomes, last_update: g.updated }] });
}
// Le partite non aggiornate in questo giro restano con le quote del giro precedente (se non ancora iniziate).
try {
  const fresh = new Set(rows.map(r => r.event));
  const old = JSON.parse(readFileSync(OUT, "utf8")).odds || [];
  for (const r of old) if (!fresh.has(r.event) && Date.parse(r.commence_time) > Date.now()) rows.push(r);
} catch {}
writeFileSync(OUT, JSON.stringify({ source: "Bzzoiro Sports Data", note: "Quote medie di mercato. Uso nel sito consentito dalla licenza; vietata la ridistribuzione dei dati grezzi.",
  generatedAt: new Date().toISOString(), requests, events: new Set(rows.map(r => r.event)).size, odds: rows }));
console.log("Limite giornaliero (intestazioni):", JSON.stringify(limitHeaders));
console.log(JSON.stringify({ requests, oddsRowsRead: odds.length, savedRows: rows.length, matches: new Set(rows.map(r => r.event)).size }));
