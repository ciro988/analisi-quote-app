// Live data / line-ups proxy for PitchAPI. The key stays on the server (Cloudflare secret PITCHAPI_API_KEY).
const KINDS = { live: "/live", lineups: "/lineups", stats: "/stats", events: "/events", momentum: "/momentum", match: "" };
const json = (body, status = 200, maxAge = 0) => new Response(JSON.stringify(body), {
  status,
  headers: { "content-type": "application/json; charset=utf-8", "cache-control": maxAge ? `public, max-age=${maxAge}` : "no-store" }
});

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const origin = request.headers.get("Origin");
  if (origin && origin !== url.origin) return json({ error: "Richiesta non consentita." }, 403);
  const kind = url.searchParams.get("kind") || "live";
  const match = url.searchParams.get("match") || "";
  if (!(kind in KINDS) || !/^m_[A-Za-z0-9]{3,20}$/.test(match)) return json({ error: "Parametri non validi." }, 400);
  if (!env.PITCHAPI_API_KEY) return json({ error: "Dati live non attivi: aggiungi il segreto PITCHAPI_API_KEY nelle impostazioni Cloudflare Pages." }, 503);
  const maxAge = kind === "live" ? 25 : 300;
  const cacheKey = new Request(url.origin + "/__winpulse_cache/pitch?" + kind + "=" + match, { method: "GET" });
  const cache = typeof caches !== "undefined" ? caches.default : null;
  if (cache) { const hit = await cache.match(cacheKey); if (hit) return hit; }
  try {
    const upstream = await fetch("https://api.pitchapi.dev/v1/matches/" + match + KINDS[kind], { headers: { "X-API-KEY": env.PITCHAPI_API_KEY, accept: "application/json" } });
    const payload = await upstream.json().catch(() => ({}));
    if (!upstream.ok) return json({ error: "Il fornitore non ha restituito i dati (" + upstream.status + ")." }, 502);
    const response = json({ data: payload.data ?? payload, fetchedAt: new Date().toISOString() }, 200, maxAge);
    if (cache) await cache.put(cacheKey, response.clone());
    return response;
  } catch (error) {
    return json({ error: "Errore temporaneo nel collegamento ai dati live." }, 502);
  }
}
