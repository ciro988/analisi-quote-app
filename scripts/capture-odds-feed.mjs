// WINPULSE · raccolta centralizzata delle quote ODSS (3 volte al giorno).
// È l'UNICO punto che chiama il fornitore: salva site/data/odds-feed.json (partite) e
// site/data/odds-feed-player.json (giocatori). Sito, bot, Quota del giorno e controlli leggono questi file.
// Piano gratuito ODSS: 500 richieste ogni 30 giorni. Qui: al massimo 3 pagine partite + 1 pagina giocatori
// per giro, 3 giri al giorno = 12 richieste al giorno (~360 al mese), con una riserva minima.
import { writeFileSync } from "node:fs";

const BASE = process.env.WINPULSE_BASE || "https://winpulse.pages.dev";
const token = process.env.WINPULSE_AUTOMATION_TOKEN;
if (!token) { console.log("WINPULSE_AUTOMATION_TOKEN assente: quote non aggiornate."); process.exit(0); }

const MATCH_MARKETS = "1x2,dc,ou,btts,team_total,multigol,dnb,corners_ou,cards_ou";
const MATCH_PAGES = Number(process.env.ODDS_MATCH_PAGES || 3);
const PLAYER_PAGES = Number(process.env.ODDS_PLAYER_PAGES || 1);
const RESERVE = Number(process.env.ODDS_QUOTA_RESERVE || 15);
const MAX_BYTES = 20 * 1024 * 1024;

let quotaRemaining = null, quotaLimit = null, quotaReset = null;
async function collect(content, query, maxPages) {
  const rows = [], books = new Set(); let after = "", pages = 0, error = null;
  while (pages < maxPages) {
    if (quotaRemaining !== null && quotaRemaining <= RESERVE) { error = "riserva richieste raggiunta (" + quotaRemaining + " rimaste)"; break; }
    const q = new URLSearchParams({ refresh: "1", content, ...query }); if (after) q.set("after", after);
    const r = await fetch(BASE + "/api/odds?" + q, { headers: { authorization: "Bearer " + token, "user-agent": "winpulse-odds-feed" } });
    const page = await r.json().catch(() => ({}));
    if (!r.ok) { error = "HTTP " + r.status + " " + (page.error || "") + (page.retryAt ? " · richieste di nuovo disponibili dal " + page.retryAt : ""); if (page.retryAt) quotaReset = page.retryAt; break; }
    if (page.snapshot) { error = "il sito non ha riconosciuto il token: nessuna richiesta al fornitore"; break; }
    pages++;
    const left = Number(page.quotaRemaining); if (Number.isFinite(left)) quotaRemaining = left;
    const lim = Number(page.quotaLimit); if (Number.isFinite(lim)) quotaLimit = lim;
    if (page.quotaReset) quotaReset = page.quotaReset;
    for (const row of page.odds || []) rows.push(row);
    for (const b of page.bookmakers || []) books.add(b);
    after = page.next_after || ""; if (!after) break;
  }
  return { rows, books: [...books], pages, error };
}

function save(file, content, res) {
  if (!res.rows.length) { console.log(file + ": nessuna riga nuova, resta il file precedente." + (res.error ? " Motivo: " + res.error : "")); return; }
  let odds = res.rows.slice().sort((a, b) => String(a.commence_time || "").localeCompare(String(b.commence_time || "")));
  let text = "";
  for (;;) {
    text = JSON.stringify({ source: "ODSS", generatedAt: new Date().toISOString(), content, pages: res.pages, quotaRemaining, quotaLimit, quotaReset,
      bookmakerCount: res.books.length, bookmakers: res.books, events: new Set(odds.map(r => r.event_id || r.event)).size, odds });
    if (text.length <= MAX_BYTES || odds.length < 100) break;
    odds = odds.slice(0, Math.floor(odds.length * 0.85)); // troppo grande: si tengono le partite più vicine
  }
  writeFileSync(file, text);
  console.log(file + ":", odds.length, "righe,", JSON.parse(text).events, "partite,", (text.length / 1048576).toFixed(1), "MB" + (res.error ? " · fermato: " + res.error : ""));
}

const match = await collect("match", { market: MATCH_MARKETS, days: "3" }, MATCH_PAGES);
save("site/data/odds-feed.json", "match", match);
const player = await collect("player", { days: "2" }, PLAYER_PAGES);
save("site/data/odds-feed-player.json", "player", player);
console.log(JSON.stringify({ quotaRemaining, quotaLimit, quotaReset, matchPages: match.pages, playerPages: player.pages, errors: [match.error, player.error].filter(Boolean) }));
