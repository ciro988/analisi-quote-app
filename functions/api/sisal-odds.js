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
    const sisal = books.find(b => /sisal/i.test(String(b.key || "") + " " + String(b.name || "")));
    if (!sisal) return json({ error: "Sisal non risulta nell'elenco dei bookmaker attivi del feed. Nessuna quota è stata simulata." }, 424);

    const query = new URLSearchParams({
      sport: "calcio",
      bookmakers: sisal.key,
      state: "prematch",
      limit: "500",
      content: url.searchParams.get("content") === "player" ? "player" : "all"
    });
    const market = url.searchParams.get("market");
    const period = url.searchParams.get("period");
    const league = url.searchParams.get("league");
    if (market) query.set("market", market);
    if (period) query.set("period", period);
    if (league) query.set("league", league);

    const oddsResponse = await fetch(API + "/odds?" + query.toString(), { headers: auth });
    const payload = await oddsResponse.json().catch(() => ({}));
    if (!oddsResponse.ok) return json({ error: payload.error || "Il fornitore non ha restituito le quote." }, oddsResponse.status);
    return json({
      ...payload,
      provider: "odss-api",
      bookmaker: sisal.key,
      quotaRemaining: oddsResponse.headers.get("X-Quota-Remaining"),
      quotaLimit: oddsResponse.headers.get("X-Quota-Limit"),
      mock: false
    });
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento al fornitore: " + (error?.message || "errore sconosciuto") }, 502);
  }
}
