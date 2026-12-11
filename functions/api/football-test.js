const json = (body, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": "same-origin"
  }
});

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const origin = request.headers.get("Origin");

  if (origin && origin !== url.origin) {
    return json({ ok: false, error: "Richiesta non consentita." }, 403);
  }

  const apiKey = env.API_FOOTBALL_KEY;
  if (!apiKey) {
    return json({
      ok: false,
      error: "Secret API_FOOTBALL_KEY non configurato in Cloudflare Pages."
    }, 503);
  }

  try {
    // The provider's status endpoint verifies authentication and does not
    // consume the daily API quota. Never return account identity fields.
    const upstream = await fetch("https://v3.football.api-sports.io/status", {
      method: "GET",
      headers: { "x-apisports-key": apiKey }
    });
    const payload = await upstream.json().catch(() => null);

    const providerErrors = Array.isArray(payload?.errors) ? payload.errors : (payload?.errors && typeof payload.errors === "object" ? Object.values(payload.errors) : []);
    if (!upstream.ok || !payload || providerErrors.length) {
      return json({
        ok: false,
        error: "API-Football non ha convalidato la richiesta.",
        providerStatus: upstream.status,
        details: providerErrors.length ? providerErrors : undefined
      }, 502);
    }

    const responseData = payload.response && typeof payload.response === "object" && !Array.isArray(payload.response)
      ? payload.response
      : {};
    const subscription = responseData.subscription && typeof responseData.subscription === "object" ? responseData.subscription : {};
    const requests = responseData.requests && typeof responseData.requests === "object" ? responseData.requests : {};
    const account = responseData.account && typeof responseData.account === "object" ? responseData.account : {};
    const authenticated = Boolean(
      Object.keys(account).length &&
      Object.keys(subscription).length &&
      Object.keys(requests).length
    );

    return json({
      ok: authenticated && subscription.active === true,
      provider: "API-Football",
      authenticated,
      subscriptionActive: subscription.active === true,
      plan: subscription.plan || null,
      subscriptionEnd: subscription.end || null,
      requestsUsedToday: Number.isFinite(Number(requests.current)) ? Number(requests.current) : null,
      dailyRequestLimit: Number.isFinite(Number(requests.limit_day)) ? Number(requests.limit_day) : null,
      providerHttpStatus: upstream.status,
      diagnostic: {
        responseType: Array.isArray(payload.response) ? "array" : typeof payload.response,
        responseFields: Object.keys(responseData),
        results: Number.isFinite(Number(payload.results)) ? Number(payload.results) : null,
        hasProviderErrors: Array.isArray(payload.errors) && payload.errors.length > 0
      },
      checkedAt: new Date().toISOString()
    }, authenticated && subscription.active === true ? 200 : 503);
  } catch {
    return json({
      ok: false,
      error: "Errore temporaneo durante il collegamento ad API-Football."
    }, 502);
  }
}
