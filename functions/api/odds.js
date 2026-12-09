const SPORTS = {
  "Serie A": "soccer_italy_serie_a",
  "Premier League": "soccer_epl",
  "Bundesliga": "soccer_germany_bundesliga",
  "La Liga": "soccer_spain_la_liga",
  "Ligue 1": "soccer_france_ligue_one",
  "Champions League": "soccer_uefa_champs_league",
  "Europa League": "soccer_uefa_europa_league",
  "Conference League": "soccer_uefa_europa_conference_league"
};
const json = (body, status = 200, headers = {}) => new Response(JSON.stringify(body), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=60, s-maxage=120", ...headers }
});
const keyFor = name => String(name || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "_");
export async function onRequestGet({ request, env }) {
  const apiKey = env.THE_ODDS_API_KEY;
  if (!apiKey) return json({ error: "Quote non configurate: aggiungi THE_ODDS_API_KEY nei segreti di Cloudflare Pages." }, 503, { "cache-control": "no-store" });
  const url = new URL(request.url);
  const requested = (url.searchParams.get("competitions") || "").split(",").map(x => x.trim()).filter(Boolean);
  const selected = requested.length ? requested.filter(x => SPORTS[x]) : ["Serie A", "Premier League", "Bundesliga", "La Liga", "Ligue 1", "Champions League", "Europa League", "Conference League"];
  if (!selected.length) return json({ error: "Nessuna competizione valida selezionata." }, 400);
  const all = [];
  const errors = [];
  let remaining = null;
  for (const competition of selected) {
    const sport = SPORTS[competition];
    const params = new URLSearchParams({ apiKey, regions: "eu", markets: "h2h,totals,btts", oddsFormat: "decimal", dateFormat: "iso" });
    try {
      const response = await fetch("https://api.the-odds-api.com/v4/sports/" + sport + "/odds/?" + params.toString(), { headers: { accept: "application/json" } });
      remaining = response.headers.get("x-requests-remaining") ?? remaining;
      const payload = await response.json().catch(() => []);
      if (!response.ok) { errors.push(competition + ": " + (payload.message || "HTTP " + response.status)); continue; }
      for (const event of Array.isArray(payload) ? payload : []) {
        const grouped = new Map();
        for (const book of event.bookmakers || []) for (const market of book.markets || []) {
          const mk = market.key === "h2h" ? "1x2" : market.key === "totals" ? "ou" : market.key === "btts" ? "btts" : null;
          if (!mk) continue;
          const pointValues = mk === "ou" ? [...new Set((market.outcomes || []).map(x => x.point).filter(x => x != null))] : [null];
          for (const point of pointValues) {
            const id = mk + ":" + (point == null ? "" : point);
            if (!grouped.has(id)) grouped.set(id, { event: event.home_team + " – " + event.away_team, home_team: event.home_team, away_team: event.away_team, commence_time: event.commence_time, competition, market: mk, line: point, bookmakers: [] });
            const outcomes = {};
            for (const outcome of market.outcomes || []) {
              if (mk === "1x2") {
                if (outcome.name === event.home_team) outcomes.HOME = outcome.price;
                else if (outcome.name === event.away_team) outcomes.AWAY = outcome.price;
                else if (String(outcome.name).toLowerCase() === "draw") outcomes.DRAW = outcome.price;
              } else if (mk === "btts") outcomes[String(outcome.name).toUpperCase()] = outcome.price;
              else if (outcome.point === point) outcomes[String(outcome.name).toUpperCase()] = outcome.price;
            }
            if (Object.keys(outcomes).length) grouped.get(id).bookmakers.push({ key: book.key, name: book.title || book.key, last_update: book.last_update, outcomes });
          }
        }
        all.push(...grouped.values());
      }
    } catch (error) { errors.push(competition + ": " + (error?.message || "errore di rete")); }
  }
  return json({ provider: "The Odds API", region: "eu", odds: all, competitions: selected, bookmakerCount: new Set(all.flatMap(x => x.bookmakers.map(b => b.key))).size, errors, requestsRemaining: remaining, fetchedAt: new Date().toISOString(), mock: false }, 200, { "cache-control": "public, max-age=60, s-maxage=120" });
}