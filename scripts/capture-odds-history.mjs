import fs from "node:fs/promises";
const expandBooks = row => { if (Array.isArray(row.b) && !row.bookmakers) { row.bookmakers = row.b.flatMap(([keys, outcomes]) => keys.map(k => { const i = k.indexOf("="); return i > 0 ? { key: k.slice(0, i), name: k.slice(i + 1), outcomes } : { key: k, name: k, outcomes }; })); delete row.b; } return row; };

export function buildSnapshot(payload, capturedAt = new Date().toISOString()) {
  if (!payload || payload.mock || !Array.isArray(payload.odds) || !payload.odds.length) {
    throw new Error("Il feed non contiene quote reali utilizzabili.");
  }
  const rows = payload.odds.slice(0, 250).map(row => ({
    event: row.event || [row.home_team, row.away_team].filter(Boolean).join(" – "),
    home: row.home_team || "",
    away: row.away_team || "",
    competition: row.competition || row.league || "",
    market: row.market || row.market_name || "",
    line: row.line ?? null,
    commence_time: row.commence_time || row.start_time || "",
    // al massimo 12 bookmaker per riga: lo storico resta leggero da aprire sul telefono
    bookmakers: (expandBooks(row).bookmakers || []).filter(book => book.is_exchange !== true).slice(0, 12).map(book => ({
      name: book.name || book.title || book.key || "Bookmaker",
      updated: book.last_update || null,
      outcomes: book.outcomes || {}
    }))
  })).filter(row => row.event && row.bookmakers.length);
  if (!rows.length) throw new Error("Il feed non contiene righe con bookmaker e quote.");
  return {
    id: capturedAt,
    capturedAt,
    feedAt: payload.fetchedAt || null,
    provider: payload.provider || "odss-api",
    truncated: Boolean(payload.truncated || payload.next_after || payload.odds.length > 250 || Number(payload.returned || payload.odds.length) > payload.odds.length),
    returned: Number(payload.returned || payload.odds.length),
    rows
  };
}

export function mergeSnapshots(existing, snapshot, limit = 30) {
  const prior = Array.isArray(existing) ? existing : [];
  return [snapshot, ...prior.filter(item => item && item.capturedAt !== snapshot.capturedAt)]
    .sort((a, b) => String(b.capturedAt).localeCompare(String(a.capturedAt)))
    .slice(0, limit);
}

async function main() {
  const endpoint = process.env.WINPULSE_ODDS_ENDPOINT || "https://winpulse.pages.dev/api/odds?content=match";
  const output = process.env.WINPULSE_ODDS_HISTORY_FILE || "site/data/odds-history/snapshots.json";
  const response = await fetch(endpoint, {
    headers: { Origin: "https://winpulse.pages.dev", Accept: "application/json" },
    signal: AbortSignal.timeout(60000),
    cache: "no-store"
  });
  const payload = await response.json().catch(() => ({}));
  try { const evs = new Set((payload.odds || []).map(r => r.event_id || r.event)); const mk = {}; for (const r of payload.odds || []) mk[r.market] = (mk[r.market] || 0) + 1;
    console.log(JSON.stringify({ quotaRemaining: payload.quotaRemaining, quotaLimit: payload.quotaLimit, pageRows: (payload.odds || []).length, pageEvents: evs.size, topMarkets: Object.entries(mk).sort((a, b) => b[1] - a[1]).slice(0, 12) })); } catch {}
  if (!response.ok || !Array.isArray(payload.odds)) { console.log("Quote non disponibili in questo momento, rilevazione saltata:", payload.error || `HTTP ${response.status}`); return; }
  const snapshot = buildSnapshot(payload);
  let existing = [];
  try {
    const saved = JSON.parse(await fs.readFile(output, "utf8"));
    if (Array.isArray(saved)) existing = saved;
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
  const merged = mergeSnapshots(existing, snapshot, 30);
  await fs.mkdir(output.slice(0, output.lastIndexOf("/")), { recursive: true });
  await fs.writeFile(output, JSON.stringify(merged) + "\n");
  console.log(JSON.stringify({ capturedAt: snapshot.capturedAt, feedAt: snapshot.feedAt, rows: snapshot.rows.length, snapshots: merged.length, truncated: snapshot.truncated }));
}

if (process.argv[1] && new URL(import.meta.url).pathname === process.argv[1]) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
