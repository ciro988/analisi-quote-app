import { fetchSiteData } from "../_lib/site-data.js";
const API = "https://odss-api.com/api/v1";
const PAGE_SIZE = 5000;
// One bounded page prevents large bookmaker feeds from exceeding the
// Cloudflare Pages CPU budget. Each returned market row still includes all
// bookmakers supplied by ODSS.
const MAX_PAGES = 1;

const json = (body, status = 200, extra = {}) => new Response(JSON.stringify(body), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra }
});

// Quote salvate dall'automazione: nessuna richiesta al fornitore.
async function serveSnapshot(request, url, content) {
  if (url.searchParams.get("after")) return json({ odds: [], next_after: null, returned: 0, provider: "odss-api", snapshot: true, content });
  try {
    const r = await fetchSiteData("/data/odds-feed" + (content === "player" ? "-player" : "") + ".json", request, { cache: "no-store" });
    if (!r.ok) return json({ error: "Quote non ancora disponibili: la prossima raccolta automatica le aggiornerà.", snapshot: true }, 503);
    const data = await r.json();
    let odds = Array.isArray(data.odds) ? data.odds : [];
    const league = (url.searchParams.get("league") || "").trim().toLowerCase();
    if (league) odds = odds.filter(row => String(row.league || "").toLowerCase().includes(league));
    return json({
      count: odds.length, returned: odds.length, state: "prematch", odds, next_after: null, provider: "odss-api",
      bookmakerCount: data.bookmakerCount || 0, bookmakers: data.bookmakers || [], playerOddsCount: content === "player" ? odds.length : 0,
      content, quotaRemaining: data.quotaRemaining ?? null, quotaLimit: data.quotaLimit ?? null, pagesFetched: 0,
      recordsFetched: odds.length, fetchedAt: data.generatedAt, snapshot: true, truncated: false, mock: false
    }, 200, { "cache-control": "public, max-age=300" });
  } catch (error) {
    return json({ error: "Quote salvate non leggibili: " + (error?.message || "errore") }, 502);
  }
}

export async function onRequestGet(context) {
  const { request, env } = context;
  const url = new URL(request.url);
  const mode = url.searchParams.get("mode") || "odds";
  const requestedContent = url.searchParams.get("content") === "player" ? "player" : "match";

  if (mode === "demo") {
    const upstream = await fetch("https://odss-api.com/api/v1/mock/odds?sport=calcio&market=1x2&limit=3");
    const payload = await upstream.json().catch(() => ({}));
    return json({ ...payload, mock: true, provider: "ODSS API", notice: "DATI SINTETICI: non sono quote reali e non vanno usati per scommettere." }, upstream.status);
  }

  const origin = request.headers.get("Origin");
  if (origin && origin !== url.origin) {
    return json({ error: "Richiesta non consentita." }, 403);
  }
  // Risparmio richieste: il piano ODSS ha 500 richieste al mese. Il fornitore viene chiamato SOLO
  // dall'automazione delle quote (refresh=1 con il token WINPULSE_AUTOMATION_TOKEN), che salva le quote
  // in /data/odds-feed*.json. Tutti gli altri (sito, bot, Quota del giorno, controlli) leggono quel file.
  const isRefresh = url.searchParams.get("refresh") === "1" && env.WINPULSE_AUTOMATION_TOKEN &&
    request.headers.get("authorization") === "Bearer " + env.WINPULSE_AUTOMATION_TOKEN;
  if (!isRefresh) return serveSnapshot(request, url, requestedContent);
  if (!env.ODSS_API_KEY) {
    return json({ error: "Chiave quote non configurata. Aggiungi ODSS_API_KEY tra i segreti Cloudflare Pages." }, 503);
  }

  const requestedAfter = url.searchParams.get("after") || "";
  // Keep the upstream cursor filters identical across all pages in a 15-minute window.
  const windowStart = Math.floor(Date.now() / (15 * 60 * 1000)) * (15 * 60 * 1000);
  const requestedLeague = (url.searchParams.get("league") || "").trim();
  const cacheUrl = new URL(url.origin + "/__winpulse_cache/odds?window=7d&window_start=" + windowStart + "&content=" + requestedContent + "&league=" + encodeURIComponent(requestedLeague) + "&after=" + encodeURIComponent(requestedAfter));
  const cacheKey = new Request(cacheUrl.toString(), { method: "GET" });
  const edgeCache = typeof caches !== "undefined" ? caches.default : null;
  if (edgeCache) {
    const cached = isRefresh ? null : await edgeCache.match(cacheKey);
    if (cached) return cached;
  }

  try {
    const query = new URLSearchParams({
      sport: "calcio",
      state: "prematch",
      limit: String(PAGE_SIZE),
      content: requestedContent,
      commence_from: new Date(windowStart - 5 * 60 * 1000).toISOString(),
      commence_to: new Date(windowStart + Math.max(1, Math.min(7, Number(url.searchParams.get("days")) || 7)) * 24 * 60 * 60 * 1000).toISOString()
    });
    const markets = (url.searchParams.get("market") || "").replace(/[^a-z0-9_,:]/gi, "");
    if (markets) query.set("market", markets);
    // Do not restrict playable_it: WINPULSE can compare every bookmaker
    // returned by the provider, including international books.
    const league = url.searchParams.get("league");
    if (league) query.set("league", league);

    const allOdds = [];
    const books = new Set();
    const seenCursors = new Set();
    let firstPayload = null;
    let lastResponse = null;
    let nextAfter = null;
    let pagesFetched = 0;

    while (pagesFetched < MAX_PAGES) {
      const pageQuery = new URLSearchParams(query);
      if (nextAfter) pageQuery.set("after", nextAfter);
      else if (requestedAfter) pageQuery.set("after", requestedAfter);
      const oddsResponse = await fetch(API + "/odds?" + pageQuery.toString(), {
        headers: { "x-api-key": env.ODSS_API_KEY, "accept": "application/json" }
      });
      const payload = await oddsResponse.json().catch(() => ({}));
      lastResponse = oddsResponse;

      if (!oddsResponse.ok) {
        return json({
          error: payload.error || "Il fornitore non ha restituito le quote.",
          code: payload.code || "upstream_error",
          retryAt: payload.retry_at || null,
          pagesFetched,
          recordsFetched: allOdds.length
        }, oddsResponse.status);
      }

      if (!firstPayload) firstPayload = payload;
      pagesFetched += 1;

      const pageOdds = Array.isArray(payload.odds) ? payload.odds : [];
      for (const row of pageOdds) {
        // Risposta compatta: per ogni bookmaker solo chiave, nome (se diverso) e quote. Prima erano 19 MB e bloccavano il telefono.
        let rowUpdate = row.last_update || null;
        const bookmakers = (Array.isArray(row.bookmakers) ? row.bookmakers : [])
          .filter(book => book.is_exchange !== true && book.outcomes && Object.keys(book.outcomes).length)
          .map(book => {
            if (book.last_update && (!rowUpdate || book.last_update > rowUpdate)) rowUpdate = book.last_update;
            const key = book.key || null, name = book.name || book.title || book.key || "Bookmaker";
            const out = { key, outcomes: book.outcomes };
            if (name !== key) out.name = name;
            return out;
          });
        for (const book of bookmakers) if (book.key) books.add(book.key);
        if (bookmakers.length) {
          // Bookmaker con quote identiche (stessa piattaforma) raggruppati: [[chiavi], quote].
          const groups = new Map();
          for (const b of bookmakers) { const k = JSON.stringify(b.outcomes); if (!groups.has(k)) groups.set(k, [[], b.outcomes]); groups.get(k)[0].push(b.name ? b.key + "=" + b.name : b.key); }
          const item = { event_id: row.event_id || null, event: row.event || null, league: row.league || row.competition || null, market: row.market || null, home_team: row.home_team || null, away_team: row.away_team || null, commence_time: row.commence_time || row.start_time || null, b: [...groups.values()] };
          for (const k of ["market_key", "market_name", "period", "time_period", "player"]) if (row[k]) item[k] = row[k];
          if (row.line != null) item.line = row.line;
          if (row.scope && row.scope !== "match") item.scope = row.scope;
          if (rowUpdate) item.last_update = String(rowUpdate).slice(0, 16);
          allOdds.push(item);
        }
      }

      nextAfter = payload.next_after || null;
      if (!nextAfter) break;
      if (seenCursors.has(nextAfter)) {
        return json({
          error: "Il fornitore ha restituito un cursore di paginazione ripetuto. Aggiorna il feed e riprova.",
          code: "pagination_cursor_repeated",
          pagesFetched,
          recordsFetched: allOdds.length
        }, 502);
      }
      seenCursors.add(nextAfter);
    }

    const playerOddsCount = allOdds.filter(row =>
      row.player || String(row.scope || "").toLowerCase() === "player"
    ).length;
    const quotaRemaining = lastResponse.headers.get("X-Quota-Remaining")
      || lastResponse.headers.get("X-RateLimit-Remaining");
    const quotaLimit = lastResponse.headers.get("X-Quota-Limit")
      || lastResponse.headers.get("X-RateLimit-Limit");
    const quotaReset = lastResponse.headers.get("X-RateLimit-Reset") || lastResponse.headers.get("X-Quota-Reset") || null;

    const response = json({
      count: firstPayload.count ?? allOdds.length,
      returned: allOdds.length,
      state: firstPayload.state || "prematch",
      odds: allOdds,
      next_after: nextAfter,
      provider: "odss-api",
      bookmakerCount: books.size,
      bookmakers: [...books],
      playerOddsCount,
      content: requestedContent,
      quotaRemaining,
      quotaLimit,
      quotaReset,
      pagesFetched,
      recordsFetched: allOdds.length,
      fetchedAt: new Date().toISOString(),
      truncated: Boolean(nextAfter),
      mock: false
    }, 200, { "cache-control": "public, max-age=900" });
    if (edgeCache) {
      const put = edgeCache.put(cacheKey, response.clone());
      if (context.waitUntil) context.waitUntil(put);
      else await put;
    }
    return response;
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento al fornitore: " + (error?.message || "errore sconosciuto") }, 502);
  }
}
