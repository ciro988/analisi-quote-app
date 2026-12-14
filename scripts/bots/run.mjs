// I bot di WINPULSE. Girano ogni 30 minuti su GitHub Actions e avvisano con le notifiche del sito.
//  - schedine:   chiude come vinte o perse le schedine salvate (sincronizzate) e te lo notifica.
//  - formazioni: quando escono le formazioni ufficiali delle partite delle tue giocate di oggi,
//                ricalcola le probabilità tenendo conto dei titolari abituali assenti e ti avvisa
//                se manca un giocatore importante o se la probabilità scende.
//  - occasioni:  cerca giocate molto probabili pagate da un bookmaker più del giusto (ogni 3 ore).
//  - quote:      segue le quote principali (1X2, Over/Under 2.5, Goal/No Goal) e avvisa quando una
//                quota crolla (−12% o più rispetto alla prima lettura): spesso vuol dire notizie o soldi in arrivo.
//  - settimana:  il lunedì mattina manda il resoconto della settimana appena finita (quote del giorno e schedine salvate).
// Uso: node scripts/bots/run.mjs [auto|schedine,formazioni,occasioni]   (DRY_RUN=1 per non inviare nulla)
import fs from "node:fs";
import { loadEngine, api, SITE_URL } from "./engine.mjs";

const TOKEN = process.env.WINPULSE_AUTOMATION_TOKEN || "";
const PITCH_KEY = process.env.PITCHAPI_API_KEY || "";
const DRY = process.env.DRY_RUN === "1" || !TOKEN;
const arg = process.argv[2] || "auto";
const romeNow = () => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date()).map(x => [x.type, x.value])); return { h: +p.hour, m: +p.minute }; };
const now = romeNow();
const wanted = arg === "auto"
  ? ["schedine", "formazioni", ...(now.m < 30 ? ["quote"] : []), ...(now.h === 9 && new Date().toLocaleDateString("en-US", { timeZone: "Europe/Rome", weekday: "short" }) === "Mon" ? ["settimana"] : []), ...([8, 11, 14, 17, 20].includes(now.h) && now.m < 30 ? ["occasioni"] : [])]
  : arg.split(",");
console.log("Bot da eseguire:", wanted.join(", "), DRY ? "(prova: nessuna notifica)" : "");

const client = api(TOKEN);
let bot = { state: {}, slips: [] };
if (TOKEN) { try { bot = await client.getBot(); } catch (e) { console.log("Memoria bot non disponibile:", e.message); } }
// Solo per prove locali: schedine e memoria finte.
if (DRY && process.env.BOT_TEST_SLIPS) bot.slips = JSON.parse(fs.readFileSync(process.env.BOT_TEST_SLIPS, "utf8"));
if (DRY && process.env.BOT_TEST_STATE) bot.state = JSON.parse(process.env.BOT_TEST_STATE);
const state = bot.state || {};
const sent = [];
async function notify(title, body, url) {
  sent.push(title + " — " + body);
  console.log("NOTIFICA:", title, "|", body);
  if (!DRY) { try { const r = await client.notify(title, body.slice(0, 230), url); console.log("  inviata a", r.sent, "dispositivi su", r.subscribers); } catch (e) { console.log("  invio non riuscito:", e.message); } }
}

const IT = /^(snai|sisal|pokerstars|betpassion|betitaly|elabet|winbet|fastbet|zonagioco|vincitu|codere|betsson|netwin|starcasino|eurobet|williamhill|bgame|totosi|sunbet|perlaplay|bwin|giocodigitale|admiralbet|starvegas|sportium|stanleybet|domusbet|daznbet|gioca7|staryes|netbet|casinosanremo|sportbet|888sport_it|leovegas|betflag|goldbet|lottomatica|planetwin365|eplay24|betwin360|bet365|better|unibet_it|betfair)$/i;
const E = await loadEngine();
const F = E.fn;
const dateKey = F("dateKey"), romeToday = F("romeToday"), played = F("played");
const today = romeToday();
const results = {};
async function history(comp) { if (!results[comp]) { try { results[comp] = (await F("loadResultsFor")(comp)).filter(played); } catch { results[comp] = []; } } return results[comp]; }
async function marketReady(comp) { const mf = F("loadMarketFixtures")(comp); for (let i = 0; i < 60 && mf?.loading; i++) await new Promise(r => setTimeout(r, 100)); }
const allSlips = (bot.slips || []).flatMap(row => (row.slips || []).map(s => ({ ...s, code: row.code })));

// ---------------- 1) Schedine salvate: vinte o perse ----------------
async function botSchedine() {
  state.slips ||= {};
  const first = !state.schedineInit;
  let changed = 0;
  for (const slip of allSlips) {
    const key = slip.code + ":" + slip.id;
    if (state.slips[key] === "won" || state.slips[key] === "lost") continue;
    let status = "won", wrong = null, right = 0;
    for (const p of slip.picks) {
      const hist = await history(p.competition);
      const r = hist.find(x => dateKey(x.date) === p.date && x.home === p.home && x.away === p.away);
      const ok = r ? F("settleMarket")(p.market, +r.ft_home, +r.ft_away, r.ht_home !== "" && r.ht_home != null ? +r.ht_home : null, r.ht_away !== "" && r.ht_away != null ? +r.ht_away : null) : null;
      if (ok === false) { status = "lost"; wrong ||= { ...p, score: r.ft_home + "-" + r.ft_away }; }
      else if (ok === true) right++;
      else if (status !== "lost") status = "pending";
    }
    if (status === "pending") continue;
    state.slips[key] = status; changed++;
    if (first) continue; // prima esecuzione: registra lo stato senza notificare le schedine vecchie
    const n = slip.picks.length, stake = Number(slip.stake) || 0, odd = Number(slip.odd) || 0;
    if (status === "won") await notify("✅ Schedina vinta!", `${n} su ${n} giuste · quota ${odd.toFixed(2)}` + (stake ? ` · €${stake.toFixed(2)} → €${Math.min(50000, stake * odd).toFixed(2)}` : ""), "/#mystats");
    else await notify("❌ Schedina persa", `${right}/${n} giuste. Non entrata: ${wrong.home}–${wrong.away} ${wrong.market} (${wrong.score})`, "/#mystats");
  }
  state.schedineInit = true;
  console.log(`Schedine: ${allSlips.length} controllate, ${changed} chiuse ora.`);
}

// ---------------- 2) Formazioni ufficiali ----------------
async function pitch(path) {
  const r = await fetch("https://api.pitchapi.dev/v1" + path, { headers: { "X-API-KEY": PITCH_KEY, accept: "application/json" }, signal: AbortSignal.timeout(30000) });
  if (!r.ok) throw Error("PitchAPI " + r.status);
  const j = await r.json();
  return j && typeof j === "object" && !Array.isArray(j) && "data" in j ? j.data : j;
}
const side = s => s && typeof s === "object" ? { confirmed: !!s.confirmed, starters: (s.starters || []).map(p => ({ id: p.player_id, name: p.name })), subs: (s.subs || []).map(p => ({ id: p.player_id, name: p.name })) } : null;
const playersCache = {};
async function squadPlayers(comp) {
  const key = E.C.PITCH_COMP_ALIAS[comp] || comp;
  if (playersCache[key] !== undefined) return playersCache[key];
  try {
    const idx = await (await E.w.fetch("./data/players/pitchapi-index.json")).json();
    const entry = idx.competitions?.[key];
    playersCache[key] = entry?.file ? (await (await E.w.fetch("./data/players/" + encodeURIComponent(entry.file))).json()).players || [] : null;
  } catch { playersCache[key] = null; }
  return playersCache[key];
}
// Titolari abituali assenti e quanto pesano sui gol della squadra (gol + mezzo assist).
function absences(team, lineup, players) {
  if (!players || !lineup) return { missing: [], attackShare: 0 };
  const squads = [...new Set(players.map(p => p.squadra))], squad = F("pitchFindTeam")(team, squads);
  if (!squad) return { missing: [], attackShare: 0 };
  const mine = players.filter(p => p.squadra === squad);
  const ids = new Set([...lineup.starters, ...lineup.subs].map(p => p.id));
  const contrib = p => (p.stagione?.Gol?.totale || 0) + 0.5 * (p.stagione?.Assist?.totale || 0);
  const total = mine.reduce((s, p) => s + contrib(p), 0) || 1;
  const missing = mine.filter(p => p.presenze >= 5 && (p.minutiMedia || 0) >= 55 && !ids.has(p.id)).sort((a, b) => contrib(b) - contrib(a));
  return { missing, attackShare: missing.reduce((s, p) => s + contrib(p), 0) / total, total };
}
async function botFormazioni() {
  if (!PITCH_KEY) { console.log("Formazioni: chiave PitchAPI mancante."); return; }
  state.lineups ||= {};
  const followed = [];
  for (const s of allSlips) for (const p of s.picks) if (p.date === today) followed.push({ ...p, from: "schedina salvata" });
  try {
    const dd = (await client.dailyDoubles()).dailyDoubles || [];
    for (const d of dd.filter(x => x.day === today)) for (const p of d.selections || []) followed.push({ home: p.home, away: p.away, competition: p.competition, market: p.market, prob: p.prob, date: today, from: "quota del giorno" });
  } catch { /* archivio non raggiungibile */ }
  const seen = new Set(), picks = followed.filter(p => { const k = p.home + "|" + p.away + "|" + p.market; if (seen.has(k)) return false; seen.add(k); return true; });
  console.log("Formazioni: giocate seguite oggi", picks.length);
  const byMatch = new Map();
  for (const p of picks) { const k = p.home + "|" + p.away; if (!byMatch.has(k)) byMatch.set(k, []); byMatch.get(k).push(p); }
  for (const [k, list] of byMatch) {
    const p0 = list[0], up = F("upcomingFor")({ home: p0.home, away: p0.away, date: p0.date, _competition: p0.competition });
    if (!up?.id || !up.time_utc) { console.log(" ", k, ": partita non trovata nei dati PitchAPI"); continue; }
    const mins = (new Date(up.time_utc) - Date.now()) / 60000;
    const ANY = DRY && process.env.BOT_TEST_ANYTIME === "1"; // solo prove: ignora orario e ufficialità
    if (!ANY && (mins > 100 || mins < -10)) continue;
    if (state.lineups[up.id]) continue;
    let lu; try { lu = await pitch("/matches/" + up.id + "/lineups"); } catch (e) { console.log(" ", k, e.message); continue; }
    const home = side(lu?.home), away = side(lu?.away);
    if (!home || !away || (!ANY && (!home.confirmed || !away.confirmed))) { console.log(" ", k, ": formazioni non ancora ufficiali"); continue; }
    state.lineups[up.id] = new Date().toISOString();
    const players = await squadPlayers(p0.competition);
    const aH = absences(p0.home, home, players), aA = absences(p0.away, away, players);
    const hist = await history(p0.competition); await marketReady(p0.competition);
    const base = F("estimate")(p0.home, p0.away, hist); if (!base?.ok) continue;
    const model = F("modelWithMarket")({ home: p0.home, away: p0.away, date: p0.date, _competition: p0.competition }, base, p0.competition);
    // Stima: chi manca toglie fino al 55% della sua quota di gol alla squadra (max -30%).
    const fH = Math.max(0.7, 1 - 0.55 * aH.attackShare), fA = Math.max(0.7, 1 - 0.55 * aA.attackShare);
    const adj = { ...model, lh: model.lh * fH, la: model.la * fA };
    if (model.lh1 != null) adj.lh1 = model.lh1 * fH; if (model.la1 != null) adj.la1 = model.la1 * fA;
    const before = F("marketSheet")(model) || [], after = F("marketSheet")(adj) || [];
    const lines = [];
    for (const p of list) {
      const b = before.find(r => r.name === p.market)?.prob, a = after.find(r => r.name === p.market)?.prob;
      if (b != null && a != null && Math.abs(a - b) >= 4) lines.push(`${p.market} ${b.toFixed(0)}% → ${a.toFixed(0)}%`);
    }
    const key = [...aH.missing.slice(0, 2).filter(p => (p.stagione?.Gol?.totale || 0) + (p.stagione?.Assist?.totale || 0) >= 3).map(p => p.nome), ...aA.missing.slice(0, 2).filter(p => (p.stagione?.Gol?.totale || 0) + (p.stagione?.Assist?.totale || 0) >= 3).map(p => p.nome)];
    console.log(" ", k, "assenti casa:", aH.missing.map(p => p.nome).join(", ") || "-", "| ospite:", aA.missing.map(p => p.nome).join(", ") || "-", "|", lines.join("; ") || "nessuna variazione");
    if (lines.length || key.length) await notify(`📋 Formazioni: ${p0.home}–${p0.away}`, (key.length ? "Fuori: " + key.join(", ") + ". " : "") + (lines.length ? lines.join(" · ") : "Le tue giocate non cambiano molto."), "/#mystats");
  }
}

// ---------------- 3) Occasioni di valore ----------------
async function botOccasioni() {
  state.value ||= {};
  await F("loadOdds")();
  // Solo bookmaker con licenza italiana (ADM): le altre quote non sono giocabili dall'Italia.
  for (const row of E.state.marketOdds?.odds || []) row.bookmakers = (row.bookmakers || []).filter(b => IT.test(String(b.name || b.key || "")));
  const odds = E.state.marketOdds?.odds?.length || 0;
  if (!odds) { console.log("Occasioni: quote non disponibili", E.state.oddsError || ""); return; }
  const comps = E.C.SMART_TOP_COMPS.filter(c => E.C.COMPS[c]);
  const tomorrow = new Date(Date.parse(today + "T12:00:00Z") + 86400000).toISOString().slice(0, 10);
  const fixtures = (await F("getAllUpcomingForAuto")(comps)).filter(r => [today, tomorrow].includes(dateKey(r.date)) && F("isFutureFixture")(r));
  const groups = E.C.TODAY_GROUPS, found = [];
  for (const comp of [...new Set(fixtures.map(f => f._competition))]) {
    const hist = await history(comp); await marketReady(comp);
    for (const f of fixtures.filter(x => x._competition === comp)) {
      for (const c of F("smartCandidates")(f, hist, { minProb: 60, realOnly: true, market: true })) {
        if (!groups.includes(c.group) || c.nBook < 3) continue;
        const edge = c.odd * c.prob / 100 - 1;
        if (edge >= 0.05) found.push({ f, c, edge });
      }
    }
  }
  // Una sola giocata per partita: quella con il margine più alto.
  const best = new Map();
  for (const x of found) { const k = x.f.home + "|" + x.f.away; if (!best.has(k) || best.get(k).edge < x.edge) best.set(k, x); }
  const fresh = [...best.values()].filter(x => { const k = dateKey(x.f.date) + "|" + x.f.home + "|" + x.f.away + "|" + x.c.market; const old = state.value[k]; return !old || x.c.odd >= old + 0.05; }).sort((a, b) => b.edge - a.edge).slice(0, 3);
  console.log(`Occasioni: ${fixtures.length} partite, ${odds} righe quote, ${best.size} occasioni, ${fresh.length} nuove.`);
  for (const x of fresh) state.value[dateKey(x.f.date) + "|" + x.f.home + "|" + x.f.away + "|" + x.c.market] = x.c.odd;
  if (fresh.length) await notify(`📊 ${fresh.length === 1 ? "Una quota sopra la stima" : fresh.length + " quote sopra la stima"} del modello`, fresh.map(x => `${x.f.home}–${x.f.away}: ${x.c.market} @${x.c.odd.toFixed(2)} ${x.c.bookmaker} (stima ${x.c.prob.toFixed(0)}%)`).join(" · "), "/#valuescanner");
  for (const k of Object.keys(state.value)) if (k.slice(0, 10) < today) delete state.value[k];
}

// ---------------- 4) Quote in calo ----------------
const DROP_MIN = 0.12;
const MAIN_MARKETS = { "1x2": { HOME: "1", DRAW: "X", AWAY: "2" }, btts: { YES: "Goal", NO: "No Goal" }, ou: { OVER: "Over", UNDER: "Under" } };
function expandRow(row) {
  if (Array.isArray(row.b) && !row.bookmakers) return row.b.flatMap(([keys, outcomes]) => keys.map(k => { const i = k.indexOf("="); return { name: i > 0 ? k.slice(i + 1) : k, key: i > 0 ? k.slice(0, i) : k, outcomes }; }));
  return row.bookmakers || [];
}
const median = a => { const s = a.slice().sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : null; };
async function botQuote(IT) {
  state.oddsBase ||= {};
  if (!E.state.marketOdds) await F("loadOdds")();
  const rows = E.state.marketOdds?.odds || [];
  if (!rows.length) { console.log("Quote: non disponibili", E.state.oddsError || ""); return; }
  const nowMs = Date.now(), nowIso = new Date().toISOString(), drops = [];
  for (const row of rows) {
    const market = String(row.market || row.market_name || "").toLowerCase(), names = MAIN_MARKETS[market];
    if (!names) continue;
    const line = row.line ?? null;
    if (market === "ou" && Number(line) !== 2.5) continue;
    const start = Date.parse(row.commence_time || row.start_time || "");
    if (!(start > nowMs + 10 * 60000) || start > nowMs + 2 * 86400000) continue;
    const home = row.home_team || row.home || "", away = row.away_team || row.away || "";
    if (!home || !away) continue;
    const books = expandRow(row).filter(b => b.is_exchange !== true && IT.test(String(b.key || b.name || "")));
    if (books.length < 2) continue;
    for (const [code, label] of Object.entries(names)) {
      const vals = books.map(b => Number(b.outcomes?.[code])).filter(v => v > 1.01 && v < 50);
      if (vals.length < 2) continue;
      const odd = median(vals), key = [home, away, market, line ?? "", code].join("|");
      const base = state.oddsBase[key];
      if (!base) { state.oddsBase[key] = [odd, Math.round(nowMs / 1000), Math.round(start / 1000)]; continue; }
      const [bo, bt] = base, drop = (bo - odd) / bo;
      if (drop >= DROP_MIN && bo >= 1.3) drops.push({ key, home, away, competition: row.competition || row.league || "", market: label + (market === "ou" ? " " + line : ""), from: +bo.toFixed(2), to: +odd.toFixed(2), drop: +(100 * drop).toFixed(1), since: new Date(bt * 1000).toISOString(), start: new Date(start).toISOString(), books: vals.length });
    }
  }
  drops.sort((a, b) => b.drop - a.drop);
  state.oddsDrops = { updatedAt: nowIso, rows: drops.slice(0, 40).map(({ key, ...x }) => x) };
  state.dropNotified ||= {};
  const fresh = drops.filter(x => { const old = state.dropNotified[x.key]; return !old || x.drop >= old + 5; }).slice(0, 3);
  for (const x of fresh) state.dropNotified[x.key] = x.drop;
  console.log(`Quote: ${Object.keys(state.oddsBase).length} quote seguite, ${drops.length} in calo, ${fresh.length} nuove.`);
  if (fresh.length) await notify(`📉 ${fresh.length === 1 ? "Quota in calo" : fresh.length + " quote in calo"}`, fresh.map(x => `${x.home}–${x.away} ${x.market}: ${x.from.toFixed(2)} → ${x.to.toFixed(2)} (−${x.drop.toFixed(0)}%)`).join(" · "), "/#oddsdrops");
  // Pulizia: partite iniziate.
  for (const [k, v] of Object.entries(state.oddsBase)) if (!Array.isArray(v) || v[2] * 1000 < nowMs) { delete state.oddsBase[k]; delete state.dropNotified[k]; }
  // Tetto alla memoria (il salvataggio dei bot ha un limite): tiene le partite più vicine.
  const keys = Object.keys(state.oddsBase);
  if (keys.length > 1500) for (const k of keys.sort((a, b) => state.oddsBase[a][2] - state.oddsBase[b][2]).slice(1500)) { delete state.oddsBase[k]; delete state.dropNotified[k]; }
}

// ---------------- 5) Resoconto settimanale (lunedì mattina) ----------------
async function botSettimana() {
  const monday = new Date(Date.parse(today + "T12:00:00Z")); while (monday.getUTCDay() !== 1) monday.setUTCDate(monday.getUTCDate() - 1);
  const from = new Date(monday.getTime() - 7 * 86400000).toISOString().slice(0, 10), to = new Date(monday.getTime() - 86400000).toISOString().slice(0, 10);
  if (state.weekReport === from) { console.log("Settimana: resoconto già inviato per", from); return; }
  const parts = [];
  try {
    const d = await fetch(SITE_URL + "/api/daily-doubles", { signal: AbortSignal.timeout(45000) }).then(r => r.json());
    const rows = (d.dailyDoubles || []).filter(x => x.day >= from && x.day <= to);
    const won = rows.filter(x => x.status === "won"), lost = rows.filter(x => x.status === "lost");
    if (won.length + lost.length) {
      const units = won.reduce((a, x) => a + Number(x.total_odds) - 1, 0) - lost.length;
      parts.push(`Quote del giorno: ${won.length} vinte e ${lost.length} perse (${units >= 0 ? "+" : ""}${units.toFixed(2)} unità)`);
    }
  } catch (e) { console.log("Settimana: quote del giorno non lette", e.message); }
  const mine = allSlips.filter(s => { const day = String(s.savedAt || "").slice(0, 10); return day >= from && day <= to; });
  const st = mine.map(s => state.slips?.[s.code + ":" + s.id]).filter(Boolean);
  if (st.length) parts.push(`Le tue schedine: ${st.filter(x => x === "won").length} vinte su ${st.length}`);
  state.weekReport = from;
  if (!parts.length) { console.log("Settimana: niente da riassumere."); return; }
  await notify("📊 La tua settimana", parts.join(" · ") + ". Apri Il mio saldo per il bilancio in euro.", "/#bankroll");
}

for (const name of wanted) {
  try { await ({ schedine: botSchedine, formazioni: botFormazioni, occasioni: botOccasioni, quote: () => botQuote(IT), settimana: botSettimana })[name]?.(); }
  catch (e) { console.log("Errore nel bot", name + ":", e.message); }
}
// Pulizia memoria: formazioni più vecchie di 2 giorni.
for (const [k, t] of Object.entries(state.lineups || {})) if (Date.now() - Date.parse(t) > 2 * 86400000) delete state.lineups[k];
state.lastRun = new Date().toISOString();
if (!DRY) { try { await client.saveState(state); } catch (e) { console.log("Memoria non salvata:", e.message); } }
console.log("Fatto.", sent.length, "notifiche.");
process.exit(0);
