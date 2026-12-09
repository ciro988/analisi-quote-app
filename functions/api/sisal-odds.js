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
    return json({ ...payload, mock: true, provider: "odss-api", notice: "DATI SINTETICI: non sono quote reali e non vanno usati per scommettere." }, upstream.status);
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
    const auth = { "x-api-key": env.ODSS_API_KEY, "accept": "application/json" };
    const catalogResponse = await fetch(API + "/bookmakers", { headers: auth });
    const catalog = await catalogResponse.json().catch(() => ({}));
    if (!catalogResponse.ok) return json({ error: catalog.error || "Impossibile leggere l'elenco bookmaker." }, catalogResponse.status);
    const books = Array.isArray(catalog.bookmakers) ? catalog.bookmakers : [];
    const playable = books.filter(b => b.playable_it === true && !b.is_exchange);
    if (!playable.length) return json({ error: "Nessun bookmaker ADM attivo disponibile nel feed." }, 424);

    const query = new URLSearchParams({
      sport: "calcio",
      state: "prematch",
      limit: "5000",
      content: "all",
      playable_it: "true"
    });
    const league = url.searchParams.get("league");
    if (league) query.set("league", league);

    const oddsResponse = await fetch(API + "/odds?" + query.toString(), { headers: auth });
    const payload = await oddsResponse.json().catch(() => ({}));
    if (!oddsResponse.ok) return json({ error: payload.error || "Il fornitore non ha restituito le quote." }, oddsResponse.status);
    const odds = Array.isArray(payload.odds) ? payload.odds : [];
    const bookmakerKeys = new Set(playable.map(b => b.key));
    const filteredOdds = odds.map(row => ({
      ...row,
      bookmakers: (row.bookmakers || []).filter(book => bookmakerKeys.has(book.key))
    })).filter(row => row.bookmakers.length);
    return json({
      ...payload,
      odds: filteredOdds,
      provider: "odss-api",
      bookmakerCount: playable.length,
      bookmakers: playable.map(b => ({ key: b.key, name: b.name || b.title, country: b.country, playable_it: true })),
      playerOddsCount: filteredOdds.filter(row => row.player || String(row.scope || "").toLowerCase() === "player").length,
      content: payload.content || "all",
      quotaRemaining: oddsResponse.headers.get("X-Quota-Remaining"),
      quotaLimit: oddsResponse.headers.get("X-Quota-Limit"),
      mock: false
    });
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento al fornitore: " + (error?.message || "errore sconosciuto") }, 502);
  }
}
