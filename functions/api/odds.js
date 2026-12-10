const API = "https://odss-api.com/api/v1";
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

  if (!env.WINPULSE_PRIVATE_TOKEN) {
    return json({ error: "Configurazione incompleta: aggiungi WINPULSE_PRIVATE_TOKEN tra i segreti Cloudflare Pages." }, 503);
  }
  if (request.headers.get("x-winpulse-token") !== env.WINPULSE_PRIVATE_TOKEN) {
    return json({ error: "Token privato non valido." }, 401);
  }
  if (!env.ODSS_API_KEY) {
    return json({ error: "Chiave quote non configurata. Aggiungi ODSS_API_KEY tra i segreti Cloudflare Pages." }, 503);
  }

  try {
    // One authenticated call only: /odds already includes bookmaker metadata and
    // playable_it filtering, so a separate /bookmakers request would waste quota.
    const now = Date.now();
    const query = new URLSearchParams({
      sport: "calcio",
      state: "prematch",
      limit: "5000",
      content: "all",
      playable_it: "true",
      commence_from: new Date(now - 5 * 60 * 1000).toISOString(),
      commence_to: new Date(now + 4 * 24 * 60 * 60 * 1000).toISOString()
    });
    const league = url.searchParams.get("league");
    if (league) query.set("league", league);

    const oddsResponse = await fetch(API + "/odds?" + query.toString(), {
      headers: { "x-api-key": env.ODSS_API_KEY, "accept": "application/json" }
    });
    const payload = await oddsResponse.json().catch(() => ({}));
    if (!oddsResponse.ok) {
      return json({ error: payload.error || "Il fornitore non ha restituito le quote." }, oddsResponse.status);
    }

    const odds = Array.isArray(payload.odds) ? payload.odds : [];
    const books = new Map();
    const filteredOdds = odds.map(row => ({
      ...row,
      bookmakers: (Array.isArray(row.bookmakers) ? row.bookmakers : []).filter(book => {
        if (book.playable_it === false || book.is_exchange === true) return false;
        if (book.key) books.set(book.key, {
          key: book.key,
          name: book.name || book.title || book.key,
          country: book.country || "IT",
          playable_it: book.playable_it !== false
        });
        return true;
      })
    })).filter(row => row.bookmakers.length);

    const playerOddsCount = filteredOdds.filter(row =>
      row.player || String(row.scope || "").toLowerCase() === "player"
    ).length;
    const quotaRemaining = oddsResponse.headers.get("X-Quota-Remaining")
      || oddsResponse.headers.get("X-RateLimit-Remaining");
    const quotaLimit = oddsResponse.headers.get("X-Quota-Limit")
      || oddsResponse.headers.get("X-RateLimit-Limit");

    return json({
      ...payload,
      odds: filteredOdds,
      provider: "odss-api",
      bookmakerCount: books.size,
      bookmakers: [...books.values()],
      playerOddsCount,
      content: payload.content || "all",
      quotaRemaining,
      quotaLimit,
      fetchedAt: new Date().toISOString(),
      truncated: Boolean(payload.next_after) || (Number(payload.count) > filteredOdds.length),
      mock: false
    });
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento al fornitore: " + (error?.message || "errore sconosciuto") }, 502);
  }
}
