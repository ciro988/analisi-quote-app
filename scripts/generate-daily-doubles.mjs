import { readFile } from "node:fs/promises";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const BASE = "https://winpulse.pages.dev";
const DATA = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/";
const token = process.env.WINPULSE_AUTOMATION_TOKEN;
if (!token) throw new Error("Missing GitHub secret WINPULSE_AUTOMATION_TOKEN");

const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
const clock = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Rome", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date());
const nowMinutes = Number(clock.slice(0, 2)) * 60 + Number(clock.slice(3, 5));
// Almeno 2 raddoppi al giorno: "morning" = raddoppio n.1, "afternoon" = raddoppio n.2 (nomi tenuti per l'archivio).
const SLOTS = ["morning", "afternoon"];
let slot = SLOTS[0];
const kickoffMinutes = f => { const m=String(f.time||f.kickoff||f.start_time||"").match(/^([01]?\d|2[0-3]):([0-5]\d)$/); return m ? Number(m[1])*60+Number(m[2]) : null; };
const dateKey = value => {
  const s = String(value ?? "").trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  const m = s.match(/^(\d{1,2})[\/. -](\d{1,2})[\/. -](\d{4})$/);
  return m ? m[3] + "-" + m[2].padStart(2, "0") + "-" + m[1].padStart(2, "0") : s.slice(0, 10);
};
const csv = text => {
  const rows = []; let row = [], value = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { value += '"'; i++; }
      else if (c === '"') quoted = false;
      else value += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") { row.push(value); value = ""; }
    else if (c === "\n") { row.push(value.replace(/\r$/, "")); if (row.some(x => x !== "")) rows.push(row); row = []; value = ""; }
    else value += c;
  }
  if (value || row.length) { row.push(value.replace(/\r$/, "")); rows.push(row); }
  const headers = rows.shift() || [];
  return rows.map(r => Object.fromEntries(headers.map((h, i) => [h, (r[i] ?? "").trim()])));
};
const num = v => v == null || String(v).trim() === "" ? null : Number.isFinite(Number(v)) ? Number(v) : null;
const played = r => num(r.ft_home) !== null && num(r.ft_away) !== null && dateKey(r.date) <= today;
const norm = s => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");
const kickoffIsFuture = f => {
  if (dateKey(f.date) > today) return true;
  if (dateKey(f.date) < today) return false;
  const m = String(f.time || f.kickoff || f.start_time || "").match(/([01]?\d|2[0-3])[:.]([0-5]\d)/);
  return !!m && Number(m[1]) * 60 + Number(m[2]) > nowMinutes;
};
const fact = n => { let x = 1; for (let i = 2; i <= n; i++) x *= i; return x; };
const poisson = (lambda, goals) => Math.exp(-lambda) * Math.pow(lambda, goals) / fact(goals);

async function mapLimit(items, limit, fn) {
  const out = new Array(items.length); let next = 0;
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (true) { const i = next++; if (i >= items.length) return; out[i] = await fn(items[i], i); }
  }));
  return out;
}

// Legge la stessa anagrafica campionati usata dal sito: così il generatore non
// lavora su una lista ridotta di sole coppe o su poche leghe selezionate.
const appSource = await readFile("site/app.js", "utf8");
const competitionNames = new Map([...appSource.matchAll(/"([^"]+)":"([A-Z]{3,4}_\d+_[^"]+)"/g)].map(m => [m[2], m[1]]));
const domesticSlugs = [...new Set([...appSource.matchAll(/:"([A-Z]{3,4}_\d+_[^"]+)"/g)].map(m => m[1]).filter(slug => !slug.startsWith("UEFA_")))];
const competitionSlugs = [...new Set([...appSource.matchAll(/:"([A-Z]{3,4}_\d+_[^"]+)"/g)].map(m => m[1]))];
const domesticFeeds = await mapLimit(domesticSlugs, 10, async slug => {
  const response = await fetch(DATA + slug + "/results_2627.csv");
  if (!response.ok) return null;
  const rows = csv(await response.text()).filter(played);
  if (!rows.length) return null;
  const teams = new Set(rows.flatMap(r => [r.home, r.away]).filter(Boolean));
  if (!teams.size) return null;
  const homeAvg = rows.reduce((s, r) => s + num(r.ft_home), 0) / rows.length;
  const awayAvg = rows.reduce((s, r) => s + num(r.ft_away), 0) / rows.length;
  return { slug, rows, teams, homeAvg, awayAvg };
});
const usableFeeds = domesticFeeds.filter(Boolean);
if (!usableFeeds.length) throw new Error("Nessun archivio stagionale nazionale leggibile: nessuna bolla pubblicata.");

// Per ogni club si identifica il suo campionato nazionale e si usano TUTTI i
// risultati stagionali disponibili, mai soltanto le ultime cinque partite.
const profiles = new Map();
for (const feed of usableFeeds) {
  for (const team of feed.teams) {
    const key = norm(team);
    const home = feed.rows.filter(r => r.home === team);
    const away = feed.rows.filter(r => r.away === team);
    const previous = profiles.get(key);
    const coverage = home.length + away.length;
    if (previous && previous.coverage >= coverage) continue;
    const avg = (rows, field) => rows.length ? rows.reduce((s, r) => s + num(r[field]), 0) / rows.length : null;
    profiles.set(key, {
      team, slug: feed.slug, coverage,
      homeN: home.length, awayN: away.length,
      homeFor: avg(home, "ft_home"), homeAgainst: avg(home, "ft_away"),
      awayFor: avg(away, "ft_away"), awayAgainst: avg(away, "ft_home"),
      leagueHome: feed.homeAvg, leagueAway: feed.awayAvg
    });
  }
}
// Same engine as the website (xG, recent form, self-calibration) for league matches;
// the legacy cross-league profile model below is kept for cup ties between different leagues.
const siteModel = (() => {
  try {
    const ex = (x, y) => { const i = appSource.indexOf(x), j = appSource.indexOf(y, i); if (i < 0 || j < 0) throw Error("missing " + x); return appSource.slice(i, j); };
    const sb = { state: {}, dateKey, quoteRowsForMatch: () => [], num: v => v === null || v === undefined || v === "" ? null : Number(v), played: r => r.ft_home !== "" && r.ft_home != null && Number.isFinite(Number(r.ft_home)) && Number.isFinite(Number(r.ft_away)) };
    vm.createContext(sb);
    vm.runInContext(ex("function poisson(", "function modelBacktest(") + "\n" + ex("const PITCH_COMP_ALIAS", "function loadPitchPlayers(") + "\n" + ex("function calculateOddsOutliers(", "function renderOddsOutliers(") + "\n" + ex("function upcomingFor(", "function lineupStatus(") + "\n" + ex("function absenceImpact(", "function renderLivePanel(") + ";globalThis.E=estimate;globalThis.REL=marketReliability;globalThis.P=MODEL_PARAMS;globalThis.A=attachTeamXg;globalThis.ADJ=absenceAdjust;globalThis.PCA=PITCH_COMP_ALIAS;", sb);
    // Formazioni e titolari assenti (stessa correzione della scheda partita del sito).
    try { sb.state.upcoming = JSON.parse(readFileSync("site/data/pitchapi/upcoming.json", "utf8")).matches || []; } catch { sb.state.upcoming = []; }
    sb.state.pitchPlayers = {};
    let playerIndex = null;
    try { playerIndex = JSON.parse(readFileSync("site/data/players/pitchapi-index.json", "utf8")).competitions || {}; } catch {}
    sb.loadPitchPlayers = comp => {
      const key = sb.PCA[comp] || comp;
      if (!(key in sb.state.pitchPlayers)) {
        let entry = null;
        try { const file = playerIndex?.[key]?.file; if (file) entry = { data: JSON.parse(readFileSync("site/data/players/" + file, "utf8")) }; } catch {}
        sb.state.pitchPlayers[key] = entry;
      }
      return sb.state.pitchPlayers[key];
    };
    try { const tuned = JSON.parse(readFileSync("site/data/pitchapi/model-params.json", "utf8")); if (tuned?.params) Object.assign(sb.P, tuned.params); } catch {}
    try { const xg = JSON.parse(readFileSync("site/data/pitchapi/team-xg.json", "utf8")).matches; sb.state.teamXg = xg; for (const feed of usableFeeds) sb.A(feed.rows, xg, competitionNames.get(feed.slug)); } catch {}
    return sb;
  } catch (error) { console.log("Modello del sito non disponibile, uso il modello di riserva:", error.message); return null; }
})();
// Mercati usati dalla Quota del giorno: esito, doppia chance, gol totali e GOL DI CIASCUNA SQUADRA.
const DD_MARKETS = ["1", "X", "2", "1X", "X2", "12", "Over 0.5", "Over 1.5", "Over 2.5", "Under 2.5", "Under 3.5", "Goal", "No Goal",
  "Over 0.5 gol casa", "Over 1.5 gol casa", "Under 1.5 gol casa", "Under 2.5 gol casa",
  "Over 0.5 gol ospite", "Over 1.5 gol ospite", "Under 1.5 gol ospite", "Under 2.5 gol ospite"];
function absenceMarkets(lh, la, db = 0) {
  let p1 = 0, px = 0, p2 = 0, o05 = 0, o15 = 0, o25 = 0, u35 = 0, gg = 0, mass = 0;
  const hg = new Array(12).fill(0), ag = new Array(12).fill(0);
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) {
    const p = poisson(lh, i) * poisson(la, j) * (i === j ? 1 + db : 1); mass += p;
    if (i > j) p1 += p; else if (i === j) px += p; else p2 += p;
    if (i + j >= 1) o05 += p; if (i + j >= 2) o15 += p; if (i + j >= 3) o25 += p; if (i + j <= 3) u35 += p; if (i > 0 && j > 0) gg += p;
    hg[i] += p; ag[j] += p;
  }
  const s = 100 / mass, le = (arr, k) => arr.slice(0, k + 1).reduce((x, y) => x + y, 0) * s;
  return [["1", p1 * s], ["X", px * s], ["2", p2 * s], ["1X", (p1 + px) * s], ["X2", (px + p2) * s], ["12", (p1 + p2) * s],
    ["Over 0.5", o05 * s], ["Over 1.5", o15 * s], ["Over 2.5", o25 * s], ["Under 2.5", 100 - o25 * s], ["Under 3.5", u35 * s], ["Goal", gg * s], ["No Goal", (mass - gg) * s],
    ["Over 0.5 gol casa", 100 - le(hg, 0)], ["Over 1.5 gol casa", 100 - le(hg, 1)], ["Under 1.5 gol casa", le(hg, 1)], ["Under 2.5 gol casa", le(hg, 2)],
    ["Over 0.5 gol ospite", 100 - le(ag, 0)], ["Over 1.5 gol ospite", 100 - le(ag, 1)], ["Under 1.5 gol ospite", le(ag, 1)], ["Under 2.5 gol ospite", le(ag, 2)]];
}
// Mercati in cui il modello, rifatto sulle partite passate di quel campionato, ha sbagliato troppo: si scartano.
const weakCache = new Map();
function weakMarkets(feed) {
  if (!weakCache.has(feed.slug)) {
    let weak = new Set();
    try { const r = siteModel.REL(feed.rows); weak = new Set(Object.entries(r.markets).filter(([, s]) => s.verdict === "debole").map(([k]) => k)); if (weak.size) console.log("Mercati da evitare in", feed.slug + ":", [...weak].join(", ")); }
    catch (error) { console.log("Verifica mercati non riuscita per", feed.slug, error.message); }
    weakCache.set(feed.slug, weak);
  }
  return weakCache.get(feed.slug);
}
function estimate(homeName, awayName, fixture = null) {
  const feed = usableFeeds.find(f => f.teams.has(homeName) && f.teams.has(awayName));
  if (siteModel && feed) {
    let e = siteModel.E(homeName, awayName, feed.rows);
    if (e.ok && fixture && siteModel.ADJ) {
      try {
        const adj = siteModel.ADJ({ home: homeName, away: awayName, date: dateKey(fixture.date), _competition: competitionNames.get(feed.slug) || feed.slug }, e);
        if (adj && (adj.lh !== e.lh || adj.la !== e.la)) {
          console.log("Assenze/stanchezza:", homeName, "-", awayName, "gol attesi " + Math.round(100 * (adj.lh / e.lh - 1)) + "% / " + Math.round(100 * (adj.la / e.la - 1)) + "%");
          e = { ...e, markets: absenceMarkets(adj.lh, adj.la, siteModel.P.drawBoost || 0) };
          e.fromAdj = true;
        }
      } catch (error) { console.log("Correzione assenze non applicata:", error.message); }
    }
    if (e.ok && Math.min(...e.sample) >= 3) {
      const get = k => e.markets.find(x => x[0] === k)?.[1];
      const keys = DD_MARKETS.filter(k => Number.isFinite(get(k)));
      if (["1", "X", "2", "Over 1.5", "Goal"].every(k => keys.includes(k))) return { weak: weakMarkets(feed), sample: Math.min(...e.sample), homeSample: e.sample[0], awaySample: e.sample[1], sourceHome: feed.slug, sourceAway: feed.slug, p: Object.fromEntries(keys.map(k => [k, get(k)])) };
    }
  }
  const h = profiles.get(norm(homeName)), a = profiles.get(norm(awayName));
  if (!h || !a || h.homeN < 3 || a.awayN < 3) return null;
  const values = [h.homeFor, h.homeAgainst, a.awayFor, a.awayAgainst, h.leagueHome, h.leagueAway, a.leagueHome, a.leagueAway];
  if (values.some(v => v === null || !Number.isFinite(v)) || h.leagueHome <= 0 || h.leagueAway <= 0 || a.leagueHome <= 0 || a.leagueAway <= 0) return null;
  // Attacco/difesa normalizzati sulla media del campionato di appartenenza
  // di ciascuna squadra: consente di stimare anche le coppe europee.
  const homeLambda = Math.max(.15, Math.min(4.5,
    h.leagueHome * (h.homeFor / h.leagueHome) * (a.awayAgainst / a.leagueHome)));
  const awayLambda = Math.max(.15, Math.min(4.5,
    a.leagueAway * (a.awayFor / a.leagueAway) * (h.homeAgainst / h.leagueAway)));
  return {
    sample: Math.min(h.homeN, a.awayN),
    homeSample: h.homeN, awaySample: a.awayN,
    sourceHome: h.slug, sourceAway: a.slug,
    p: Object.fromEntries(absenceMarkets(homeLambda, awayLambda))
  };
}

// Le competizioni da analizzare sono tutte quelle UEFA pubblicate nel menu.
const competitionFeeds = await mapLimit(competitionSlugs, 6, async slug => {
  const fixturesResponse = await fetch(DATA + slug + "/fixtures_2627.csv");
  if (!fixturesResponse.ok) return null;
  return { slug, fixtures: csv(await fixturesResponse.text()) };
});
const fixtures = competitionFeeds.filter(Boolean).flatMap(feed => feed.fixtures.map(f => ({ ...f, competition: feed.slug })));
const archiveResponse = await fetch(BASE + "/api/daily-doubles", { cache: "no-store" });
if (!archiveResponse.ok) throw new Error("Archivio raddoppi non disponibile: HTTP " + archiveResponse.status);
const archivePayload = await archiveResponse.json();
if (!Array.isArray(archivePayload.dailyDoubles)) throw new Error("Archivio raddoppi non valido.");
const todayRows = archivePayload.dailyDoubles.filter(row => row.day === today);
const missingSlots = SLOTS.filter(s => !todayRows.some(row => row.slot === s));
if (!missingSlots.length) {
  console.log(JSON.stringify({ day: today, published: false, reason: "I 2 raddoppi di oggi sono già pubblicati: non vengono sostituiti." }, null, 2));
  process.exit(0);
}
slot = missingSlots[0];
const usedTeams = new Set(todayRows.flatMap(row => (row.selections || []).flatMap(p => [norm(p.home), norm(p.away)])));
const upcomingFixtures = fixtures.filter(f => {
  const d = dateKey(f.date), kickoff = kickoffMinutes(f);
  // Tutte le partite di oggi non ancora iniziate: niente più divisione mattina/sera, così i 2 raddoppi escono sempre.
  return d === today && !played(f) && kickoffIsFuture(f) && kickoff !== null;
});
if (!upcomingFixtures.length) {
  console.log(JSON.stringify({ day: today, slot, published: false, fixturesRead: fixtures.length, reason: "Nessuna partita futura oggi." }, null, 2));
  process.exit(0);
}

// Il feed quote è paginato: ogni pagina viene letta una sola volta e non si
// utilizzano mai prezzi dimostrativi o quote inventate.
const expandBooks = row => { if (Array.isArray(row.b) && !row.bookmakers) { row.bookmakers = row.b.flatMap(([keys, outcomes]) => keys.map(k => { const i = k.indexOf("="); return i > 0 ? { key: k.slice(0, i), name: k.slice(i + 1), outcomes } : { key: k, name: k, outcomes }; })); delete row.b; } return row; };
const odds = []; let cursor = ""; const seen = new Set();
for (let pageNo = 0; pageNo < 4; pageNo++) {
  const url = BASE + "/api/odds?content=match" + (cursor ? "&after=" + encodeURIComponent(cursor) : "");
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) throw new Error("Odds endpoint HTTP " + response.status);
  const payload = await response.json();
  if (!Array.isArray(payload.odds)) throw new Error("Feed quote non valido.");
  odds.push(...payload.odds.map(expandBooks));
  cursor = payload.next_after || "";
  if (!cursor) break;
  if (seen.has(cursor)) throw new Error("Cursore quote ripetuto.");
  seen.add(cursor);
}
// Quote di riserva (The Odds API): solo per le partite che il feed principale non quota.
try {
  const backupRows = ["site/data/odds-backup.json", "site/data/odds-backup-oddspapi.json", "site/data/odds-backup-bzzoiro.json"].flatMap(f => { try { return JSON.parse(readFileSync(f, "utf8")).odds || []; } catch { return []; } });
  const have = new Set(odds.map(r => norm(r.home_team) + "|" + norm(r.away_team)));
  const extra = backupRows.filter(r => !have.has(norm(r.home_team) + "|" + norm(r.away_team)));
  odds.push(...extra);
  console.log("Quote di riserva aggiunte:", extra.length, "righe");
} catch { console.log("Quote di riserva non disponibili."); }
if (!odds.length) throw new Error("Nessuna quota reale disponibile: nessuna pubblicazione.");

const aliases = {
  "1": ["HOME", "home", "1", "HOME_TEAM"], "X": ["DRAW", "draw", "X"], "2": ["AWAY", "away", "2", "AWAY_TEAM"],
  "1X": ["1X", "HOME_DRAW", "HOME_OR_DRAW"], "X2": ["X2", "DRAW_AWAY", "DRAW_OR_AWAY"], "12": ["12", "HOME_AWAY", "NO_DRAW"],
  Over: ["OVER", "over", "O"], Under: ["UNDER", "under", "U"], Goal: ["YES", "yes"], "No Goal": ["NO", "no"]
};
function quoteRomeDate(row) {
  const raw = row.commence_time || row.start_time || row.startTime || row.date;
  if (!raw) return "";
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return dateKey(raw);
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d);
  const p = Object.fromEntries(parts.filter(x => x.type !== "literal").map(x => [x.type, x.value]));
  return p.year + "-" + p.month + "-" + p.day;
}
const sameTeam = (x, y) => !!x && !!y && (x === y || (x.length > 4 && y.length > 4 && (x.includes(y) || y.includes(x))));
// Gol di una squadra: righe "team totals" del feed, riconosciute dal nome mercato o dal campo squadra/lato.
const TEAM_TOTAL_KEYS = ["teamtotal", "teamtotals", "totalsteam", "teamgoals", "teamtotalgoals", "teamou", "hometotal", "awaytotal", "totalhome", "totalaway", "hometeamtotal", "awayteamtotal", "hometotals", "awaytotals", "homegoalsou", "awaygoalsou", "hometeamgoals", "awayteamgoals"];
function teamTotalSide(row, fixture) {
  const m = norm(row.market || row.market_key || row.market_name || row.key);
  if (!TEAM_TOTAL_KEYS.includes(m)) return null;
  if (/^home|totalhome/.test(m)) return "casa";
  if (/^away|totalaway/.test(m)) return "ospite";
  const side = norm(row.side || row.team_side || row.home_away || row.scope || "");
  if (side === "hometeam") return "casa";
  if (side === "awayteam") return "ospite";
  if (side === "home" || side === "1") return "casa";
  if (side === "away" || side === "2") return "ospite";
  const team = norm(row.team || row.team_name || row.participant || "");
  if (team && sameTeam(team, norm(fixture.home))) return "casa";
  if (team && sameTeam(team, norm(fixture.away))) return "ospite";
  return null;
}
function bestPrice(fixture, market) {
  const teamMarket = String(market).match(/^(Over|Under) ([\d.]+) gol (casa|ospite)$/);
  const type = teamMarket ? "team" : ["1", "X", "2"].includes(market) ? "1x2"
    : ["1X", "X2", "12"].includes(market) ? "dc"
    : ["Goal", "No Goal"].includes(market) ? "btts" : "ou";
  const allowed = type === "1x2" ? ["1x2", "h2h", "moneyline", "matchresult", "matchwinner", "fulltimeresult"]
    : type === "dc" ? ["dc", "doublechance"]
    : type === "btts" ? ["btts", "bothteamstoscore", "bothteamstoscoreyesno"]
    : ["ou", "totals", "totalgoals", "overunder", "goalsou"];
  const targetDay = Date.parse(dateKey(fixture.date) + "T00:00:00Z") / 86400000;
  const rows = odds.filter(row => {
    let home = norm(row.home_team || row.home), away = norm(row.away_team || row.away);
    if ((!home || !away) && row.event) {
      const parts = String(row.event).split(/\\s+(?:[-–—]|vs\\.?)\\s+/i);
      if (parts.length >= 2) { home = norm(parts[0]); away = norm(parts.slice(1).join(" - ")); }
    }
    if (!sameTeam(home, norm(fixture.home)) || !sameTeam(away, norm(fixture.away))) return false;
    const day = Date.parse(quoteRomeDate(row) + "T00:00:00Z") / 86400000;
    if (!Number.isFinite(targetDay) || !Number.isFinite(day) || Math.abs(day - targetDay) > 1) return false;
    const rowMarket = norm(row.market || row.market_key || row.market_name || row.key);
    if (teamMarket) { if (teamTotalSide(row, fixture) !== teamMarket[3]) return false; }
    else if (!allowed.includes(rowMarket)) return false;
    const period = norm(row.period || row.time_period || "full_time");
    if (!["fulltime", "match", "90minutes", "ft", ""].includes(period)) return false;
    if (!teamMarket && row.scope && !["match", "game", "event"].includes(norm(row.scope))) return false;
    return true;
  });
  const aliases = {
    "1": ["HOME", "home", "1", "HOME_TEAM"], "X": ["DRAW", "draw", "X"], "2": ["AWAY", "away", "2", "AWAY_TEAM"],
    "1X": ["1X", "HOME_DRAW", "HOME_OR_DRAW"], "X2": ["X2", "DRAW_AWAY", "DRAW_OR_AWAY"], "12": ["12", "HOME_AWAY", "NO_DRAW"],
    Over: ["OVER", "over", "O"], Under: ["UNDER", "under", "U"], Goal: ["YES", "yes", "OVER_YES"], "No Goal": ["NO", "no", "UNDER_NO"]
  };
  const keys = teamMarket ? [teamMarket[1].toUpperCase(), teamMarket[1].toLowerCase(), teamMarket[1][0]] : market.startsWith("Over ") ? aliases.Over : market.startsWith("Under ") ? aliases.Under : aliases[market] || [];
  const prices = [];
  for (const row of rows) {
    if ((market.startsWith("Over ") || market.startsWith("Under ")) && Math.abs(Number(row.line) - Number(market.split(" ")[1])) > .011) continue;
    if (teamMarket) teamPricesFound++;
    for (const book of row.bookmakers || []) {
      if (book.is_exchange === true) continue;
      const outcomes = book.outcomes || book.prices || {};
      for (const key of keys) {
        const value = outcomes[key] ?? outcomes[String(key).toLowerCase()];
        const odd = Number(value);
        if (Number.isFinite(odd) && odd > 1) {
          prices.push({ odd, bookmaker: book.name || book.title || book.key || "Bookmaker", updated: book.last_update || book.updated_at || row.last_update || null });
          break;
        }
      }
    }
  }
  return prices.sort((x, y) => y.odd - x.odd)[0] || null;
}

let teamPricesFound = 0;
const candidates = [];
for (const fixture of upcomingFixtures) {
  if (usedTeams.has(norm(fixture.home)) || usedTeams.has(norm(fixture.away))) continue;
  const model = estimate(fixture.home, fixture.away, fixture);
  if (!model) continue;
  for (const market of Object.keys(model.p)) {
    const probability = model.p[market];
    if (probability < 55) continue;
    if (model.weak?.has(market)) continue;
    const price = bestPrice(fixture, market);
    if (!price || price.odd < 1.12 || price.odd > 1.75) continue;
    candidates.push({
      home: fixture.home, away: fixture.away, competition: competitionNames.get(fixture.competition) || fixture.competition,
      competitionSlug: fixture.competition, date: dateKey(fixture.date), time: String(fixture.time || fixture.kickoff || fixture.start_time || "").slice(0,5), market, odd: price.odd, bookmaker: price.bookmaker,
      prob: Number(probability.toFixed(2)), sample: model.sample,
      homeSample: model.homeSample, awaySample: model.awaySample,
      statsHomeSource: model.sourceHome, statsAwaySource: model.sourceAway,
      quoteUpdated: price.updated, edge: probability / 100 * price.odd - 1
    });
  }
}
// ===== Giocate sui giocatori (tiri, tiri in porta, gol, assist, ammonizioni) =====
// Probabilità dalle statistiche stagionali del giocatore (stessa funzione del sito), quota reale dal feed giocatori.
let playerCandidates = 0, playerRows = 0;
try {
  const ex = (x, y) => { const i = appSource.indexOf(x), j = appSource.indexOf(y, i); if (i < 0 || j < 0) throw Error("missing " + x); return appSource.slice(i, j); };
  const psb = {};
  vm.runInNewContext(ex("function playerMetricForProp(", "async function runPlayerMarketAnalysis(") + ";globalThis.M=playerMetricForProp;globalThis.P=playerPropProb;", psb);
  const pOdds = []; let pc = ""; const pSeen = new Set();
  for (let pageNo = 0; pageNo < 4; pageNo++) {
    const r = await fetch(BASE + "/api/odds?content=player" + (pc ? "&after=" + encodeURIComponent(pc) : ""), { cache: "no-store" });
    if (!r.ok) break;
    const payload = await r.json();
    pOdds.push(...(payload.odds || []).map(expandBooks).filter(row => row.player || String(row.scope || "").toLowerCase() === "player"));
    pc = payload.next_after || ""; if (!pc || pSeen.has(pc)) break; pSeen.add(pc);
  }
  try { pOdds.push(...(JSON.parse(readFileSync("site/data/odds-backup-oddspapi-player.json", "utf8")).odds || [])); } catch {}
  playerRows = pOdds.length;
  const pIndex = JSON.parse(readFileSync("site/data/players/pitchapi-index.json", "utf8")).competitions || {};
  const feedCache = new Map();
  const playersFor = comp => {
    if (!feedCache.has(comp)) { let list = []; try { const f = pIndex[comp]?.file; if (f) list = JSON.parse(readFileSync("site/data/players/" + f, "utf8")).players || []; } catch {} feedCache.set(comp, list); }
    return feedCache.get(comp);
  };
  const settleMetric = { "Gol": "Gol", "Tiri": "Tiri", "Tiri in porta": "Tiri in porta", "Assist": "Assist", "Falli commessi": "Falli commessi", "Ammonizioni": "Cartellini" };
  const best = new Map();
  for (const row of pOdds) {
    const metric = psb.M(row); if (!metric || !settleMetric[metric]) continue;
    const rh = norm(row.home_team), ra = norm(row.away_team);
    const fixture = upcomingFixtures.find(f => sameTeam(rh, norm(f.home)) && sameTeam(ra, norm(f.away)) && Math.abs(Date.parse(quoteRomeDate(row) + "T00:00:00Z") - Date.parse(dateKey(f.date) + "T00:00:00Z")) <= 864e5);
    if (!fixture || usedTeams.has(norm(fixture.home)) || usedTeams.has(norm(fixture.away))) continue;
    const comp = competitionNames.get(fixture.competition) || fixture.competition;
    const named = playersFor(comp).filter(p => norm(p.nome) === norm(row.player));
    const player = named.find(p => sameTeam(norm(p.squadra), norm(fixture.home)) || sameTeam(norm(p.squadra), norm(fixture.away))) || (named.length === 1 ? named[0] : null);
    if (!player) continue;
    for (const book of row.bookmakers || []) {
      if (book.is_exchange === true) continue;
      for (const [outcome, raw] of Object.entries(book.outcomes || {})) {
        const odd = Number(raw), key = String(outcome).toUpperCase(), line = Number(row.line);
        if (!(odd > 1.01)) continue;
        let side = null, ln = line;
        if ((key === "OVER" || key.startsWith("OVER ")) && Number.isFinite(line)) side = "over";
        else if ((key === "UNDER" || key.startsWith("UNDER ")) && Number.isFinite(line)) side = "under";
        else if ((key === "YES" || key === "NO") && (metric === "Gol" || metric === "Assist")) { side = key === "YES" ? "yes" : "no"; ln = 0.5; }
        if (!side) continue;
        // Solo giocate che si trovano davvero dai bookmaker: "segna", "fa assist", "almeno N tiri/falli/cartellini".
        // "Non segna", "nessun assist" e gli Under sul giocatore non si possono giocare, quindi restano fuori dai raddoppi.
        if (side === "no" || side === "under") continue;
        const k = [fixture.home, fixture.away, player.id, metric, side, ln].join("|");
        const prev = best.get(k);
        if (!prev || odd > prev.odd) best.set(k, { fixture, player, metric, side, line: ln, odd, bookmaker: book.name || book.key || "Bookmaker", updated: book.last_update || row.last_update || null });
      }
    }
  }
  for (const x of best.values()) {
    if (x.odd < 1.12 || x.odd > 1.75) continue;
    const est = psb.P(x.player, x.metric, x.side, x.line); if (!est || est.prob < 55) continue;
    const label = x.metric === "Gol" ? (x.side === "yes" ? "segna" : "non segna") : x.metric === "Assist" ? (x.side === "yes" ? "fa assist" : "nessun assist") : (x.side === "over" ? "Over " : "Under ") + x.line + " " + x.metric.toLowerCase();
    candidates.push({
      home: x.fixture.home, away: x.fixture.away, competition: competitionNames.get(x.fixture.competition) || x.fixture.competition,
      competitionSlug: x.fixture.competition, date: dateKey(x.fixture.date), time: String(x.fixture.time || x.fixture.kickoff || x.fixture.start_time || "").slice(0, 5),
      market: (x.player.nome + " · " + label).slice(0, 80), odd: x.odd, bookmaker: x.bookmaker, prob: Number(est.prob.toFixed(2)), sample: est.sample,
      homeSample: null, awaySample: null, statsHomeSource: "PitchAPI", statsAwaySource: "PitchAPI", quoteUpdated: x.updated,
      playerId: x.player.id, player: x.player.nome, metric: settleMetric[x.metric], side: x.side, line: x.line,
      edge: est.prob / 100 * x.odd - 1
    });
    playerCandidates++;
  }
} catch (error) { console.log("Giocate giocatori non disponibili:", error.message); }
console.log("Quote giocatori lette:", playerRows, "| giocate giocatori candidate:", playerCandidates);
candidates.sort((a, b) => b.prob - a.prob || b.edge - a.edge);
let pool = candidates.slice(0, 70);
let best = null;
function consider(picks) {
  const teams = picks.flatMap(p => [norm(p.home), norm(p.away)]);
  if (new Set(teams).size !== teams.length) return;
  const total = picks.reduce((v, p) => v * p.odd, 1);
  if (total < 2 || total > 3) return;
  const score = picks.reduce((v, p) => v * p.prob / 100, 1);
  if (!best || score > best.score) best = { picks, total, score };
}
// Da 2 a 4 eventi (una sola giocata per partita): vince la combinazione con la probabilità complessiva più alta
// che arriva a quota 2.00–3.00. Con 3–4 eventi molto probabili spesso si vince più spesso che con 2 eventi rischiosi.
const MAX_EVENTS = 4;
const pickTeams = p => [norm(p.home), norm(p.away)];
function search(start, picks, odd, used) {
  if (picks.length >= 2) consider(picks);
  if (picks.length === MAX_EVENTS || odd >= 3) return;
  for (let i = start; i < pool.length; i++) {
    const c = pool[i];
    if (pickTeams(c).some(t => used.has(t))) continue;
    const next = odd * c.odd;
    if (next > 3.0001) continue;
    // Taglio: anche con le quote più alte rimaste non si arriverebbe a 2.00.
    const left = MAX_EVENTS - picks.length - 1;
    if (next * Math.pow(1.75, left) < 2) continue;
    if (best && picks.reduce((v, p) => v * p.prob / 100, c.prob / 100) <= best.score) continue;
    const u = new Set(used); pickTeams(c).forEach(t => u.add(t));
    search(i + 1, [...picks, c], next, u);
  }
}
let publishedNow = 0;
for (const currentSlot of missingSlots) {
slot = currentSlot;
best = null;
pool = candidates.filter(c => !pickTeams(c).some(t => usedTeams.has(t))).slice(0, 70);
search(0, [], 1, new Set());
if (!best) {
  console.log(JSON.stringify({
    day: today, slot, published: false, candidates: candidates.length,
    fixturesInSlot: upcomingFixtures.length, domesticLeaguesRead: usableFeeds.length,
    teamsWithSeasonProfile: profiles.size,
    teamPricesFound,
    reason: "Nessuna combinazione 2-4 selezioni con quote reali tra 2.00 e 3.00 e campioni stagionali sufficienti."
  }, null, 2));
  break;
}
const selections = best.picks.map(({ edge, ...pick }) => pick);
const payload = { day: today, slot, modelVersion: "WINPULSE-Poisson-domestic-season-home-away-v4-team-goals", selections };
const post = await fetch(BASE + "/api/daily-doubles", {
  method: "POST",
  headers: { "content-type": "application/json", "authorization": "Bearer " + token },
  body: JSON.stringify(payload)
});
const result = await post.json();
if (!post.ok) throw new Error(result.error || "Pubblicazione HTTP " + post.status);
console.log(JSON.stringify({
  day: today, slot, totalOdds: best.total.toFixed(3), selections: selections.length, winProbability: (100 * best.score).toFixed(1) + "%", teamPricesFound, playerCandidates,
  domesticLeaguesRead: usableFeeds.length, teamsWithSeasonProfile: profiles.size,
  record: result.record, created: result.ok
}, null, 2));
best.picks.forEach(p => pickTeams(p).forEach(t => usedTeams.add(t)));
publishedNow++;
}
