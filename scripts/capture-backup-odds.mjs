// WINPULSE · quote di riserva da The Odds API (segreto GitHub ODDS_API_KEY).
// Una volta al giorno legge 1X2 e Over/Under dei campionati principali e salva site/data/odds-backup.json
// nello stesso formato del feed principale. Il sito e la Quota del giorno le usano SOLO per le partite
// che il feed principale non quota. Piano gratuito: 500 crediti al mese, ogni campionato costa 2 crediti
// (2 mercati × 1 zona), quindi 7 campionati al giorno ≈ 430 crediti al mese.
import { writeFileSync } from "node:fs";

const key = process.env.ODDS_API_KEY;
const OUT = "site/data/odds-backup.json";
if (!key) { console.log("ODDS_API_KEY assente: quote di riserva non aggiornate."); process.exit(0); }

const LEAGUES = {
  soccer_italy_serie_a: "Serie A",
  soccer_epl: "Premier League",
  soccer_spain_la_liga: "La Liga",
  soccer_germany_bundesliga: "Bundesliga",
  soccer_france_ligue_one: "Ligue 1",
  soccer_uefa_champs_league: "Champions League",
  soccer_uefa_europa_league: "Europa League"
};
const MIN_LEFT = Number(process.env.ODDS_BACKUP_MIN_CREDITS || 20);

const rows = [];
const report = {};
let remaining = null;
for (const [sport, league] of Object.entries(LEAGUES)) {
  if (remaining !== null && remaining < MIN_LEFT) { report[league] = "saltato: crediti quasi finiti"; continue; }
  const url = "https://api.the-odds-api.com/v4/sports/" + sport + "/odds?regions=eu&markets=h2h,totals&oddsFormat=decimal&dateFormat=iso&apiKey=" + encodeURIComponent(key);
  let res;
  try { res = await fetch(url); } catch (error) { report[league] = "errore rete: " + error.message; continue; }
  const left = Number(res.headers.get("x-requests-remaining"));
  if (Number.isFinite(left)) remaining = left;
  if (!res.ok) {
    const text = (await res.text()).slice(0, 160);
    report[league] = "HTTP " + res.status + " " + text;
    if (res.status === 401 || res.status === 429) break;
    continue;
  }
  const events = await res.json();
  let n = 0;
  for (const ev of Array.isArray(events) ? events : []) {
    const base = { event: ev.home_team + " - " + ev.away_team, league, home_team: ev.home_team, away_team: ev.away_team, commence_time: ev.commence_time, source: "The Odds API" };
    const h2h = [], totals = new Map();
    for (const book of ev.bookmakers || []) {
      for (const m of book.markets || []) {
        if (m.key === "h2h") {
          const o = {};
          for (const x of m.outcomes || []) o[x.name === ev.home_team ? "HOME" : x.name === ev.away_team ? "AWAY" : "DRAW"] = x.price;
          if (o.HOME && o.AWAY) h2h.push({ key: book.key, name: book.title, outcomes: o, last_update: book.last_update });
        } else if (m.key === "totals") {
          for (const x of m.outcomes || []) {
            const line = Number(x.point); if (!Number.isFinite(line)) continue;
            if (!totals.has(line)) totals.set(line, new Map());
            const byBook = totals.get(line);
            if (!byBook.has(book.key)) byBook.set(book.key, { key: book.key, name: book.title, outcomes: {}, last_update: book.last_update });
            byBook.get(book.key).outcomes[String(x.name).toUpperCase()] = x.price;
          }
        }
      }
    }
    if (h2h.length) { rows.push({ ...base, market: "1x2", bookmakers: h2h }); n++; }
    for (const [line, byBook] of totals) { rows.push({ ...base, market: "ou", line, bookmakers: [...byBook.values()] }); n++; }
  }
  report[league] = n + " righe";
}
writeFileSync(OUT, JSON.stringify({ source: "The Odds API", generatedAt: new Date().toISOString(), creditsLeft: remaining, report, odds: rows }));
console.log(JSON.stringify({ rows: rows.length, creditsLeft: remaining, report }, null, 2));
