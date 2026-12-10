const API = "https://odss-api.com/api/v1";
const PAGE_SIZE = 1000;
// One bounded page prevents large bookmaker feeds from exceeding the
// Cloudflare Pages CPU budget. Each returned market row still includes all
// bookmakers supplied by ODSS.
const MAX_PAGES = 1;

const json = (body, status = 200, extra = {}) => new Response(JSON.stringify(body), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra }
});

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const mode = url.searchParams.get("mode") || "odds";

  if (mode === "demo") {
    const upstream = await fetch("https://odss-api.com/api/v1/mock/odds?sport=calcio&market=1x2&limit=3");
    const payload = await upstream.json().catch(() => ({}));
    return json({ ...payload, mock: true, provider: "ODSS API", notice: "DATI SINTETICI: non sono quote reali e non vanno usati per scommettere." }, upstream.status);
  }

  const origin = request.headers.get("Origin");
  if (origin && origin !== url.origin) {
    return json({ error: "Richiesta non consentita." }, 403);
  }
  if (!env.ODSS_API_KEY) {
    return json({ error: "Chiave quote non configurata. Aggiungi ODSS_API_KEY tra i segreti Cloudflare Pages." }, 503);
  }

  try {
    const now = Date.now();
    const query = new URLSearchParams({
      sport: "calcio",
      state: "prematch",
      limit: String(PAGE_SIZE),
      content: "all",
      commence_from: new Date(now - 5 * 60 * 1000).toISOString(),
      commence_to: new Date(now + 3 * 24 * 60 * 60 * 1000).toISOString()
    });
    // Do not restrict playable_it: WINPULSE can compare every bookmaker
    // returned by the provider, including international books.
    const league = url.searchParams.get("league");
    if (league) query.set("league", league);

    const allOdds = [];
    const books = new Map();
    const seenCursors = new Set();
    let firstPayload = null;
    let lastResponse = null;
    let nextAfter = "";
    let pagesFetched = 0;

    while (pagesFetched < MAX_PAGES) {
      const pageQuery = new URLSearchParams(query);
      pageQuery.set("after", nextAfter);
      const oddsResponse = await fetch(API + "/odds?" + pageQuery.toString(), {
        headers: { "x-api-key": env.ODSS_API_KEY, "accept": "application/json" }
      });
      const payload = await oddsResponse.json().catch(() => ({}));
      lastResponse = oddsResponse;

      if (!oddsResponse.ok) {
        return json({
          error: payload.error || "Il fornitore non ha restituito le quote.",
          code: payload.code || "upstream_error",
          pagesFetched,
          recordsFetched: allOdds.length
        }, oddsResponse.status);
      }

      if (!firstPayload) firstPayload = payload;
      pagesFetched += 1;

      const pageOdds = Array.isArray(payload.odds) ? payload.odds : [];
      for (const row of pageOdds) {
        const bookmakers = (Array.isArray(row.bookmakers) ? row.bookmakers : [])
          .filter(book => book.is_exchange !== true);
        for (const book of bookmakers) {
          if (book.key) books.set(book.key, {
            key: book.key,
            name: book.name || book.title || book.key,
            country: book.country || null
          });
        }
        if (bookmakers.length) allOdds.push({ ...row, bookmakers });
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

    return json({
      ...firstPayload,
      odds: allOdds,
      next_after: nextAfter,
      provider: "odss-api",
      bookmakerCount: books.size,
      bookmakers: [...books.values()],
      playerOddsCount,
      content: firstPayload.content || "all",
      quotaRemaining,
      quotaLimit,
      pagesFetched,
      recordsFetched: allOdds.length,
      fetchedAt: new Date().toISOString(),
      truncated: Boolean(nextAfter),
      mock: false
    });
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento al fornitore: " + (error?.message || "errore sconosciuto") }, 502);
  }
}
